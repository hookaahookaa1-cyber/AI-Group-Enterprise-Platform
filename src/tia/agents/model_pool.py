"""Per-model admission pools and provider rate-limit cooldown.

The manager is process-local by design. Production multi-worker deployments
must provide a shared, durable admission/cooldown store before claiming
cross-process quota coordination.
"""
from __future__ import annotations

from dataclasses import dataclass
import random
import threading
import time
from typing import Callable, Mapping

from .execution import AgentExecutionContext
from .model_runtime import (
    ModelAdapter,
    ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding,
    ModelRequest,
    ModelResponse,
)


class ModelPoolError(RuntimeError):
    """Base error for model pool admission and configuration."""


class ModelPoolConfigurationError(ModelPoolError):
    pass


class ModelPoolUnavailable(ModelPoolError):
    def __init__(self, message: str, *, retry_after_seconds: float = 0.0):
        super().__init__(message)
        self.retry_after_seconds = max(0.0, float(retry_after_seconds))


class ModelRateLimitError(ModelPoolError):
    """Normalized provider rate-limit signal.

    Adapters should map HTTP 429 and provider-specific quota exhaustion to this
    exception. Set retry_after_seconds from the provider's Retry-After or
    retryDelay signal when present. confirmed_not_executed is an explicit
    provider guarantee, not an inference from the HTTP status alone.
    """

    def __init__(
        self,
        message: str = "model provider rate limit reached",
        *,
        retry_after_seconds: float | None = None,
        confirmed_not_executed: bool = False,
    ):
        super().__init__(message)
        if retry_after_seconds is not None and retry_after_seconds < 0:
            raise ValueError("retry_after_seconds cannot be negative")
        self.retry_after_seconds = retry_after_seconds
        self.confirmed_not_executed = bool(confirmed_not_executed)


@dataclass(frozen=True, slots=True)
class ModelPoolKey:
    provider_id: str
    model_id: str
    quota_scope_id: str

    def __post_init__(self) -> None:
        for name in ("provider_id", "model_id", "quota_scope_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 160:
                raise ValueError(f"{name} must be non-empty text <=160 characters")


@dataclass(frozen=True, slots=True)
class ModelPoolConfig:
    key: ModelPoolKey
    max_concurrent_requests: int = 2
    base_cooldown_seconds: float = 2.0
    max_cooldown_seconds: float = 3600.0

    def __post_init__(self) -> None:
        if not isinstance(self.key, ModelPoolKey):
            raise ValueError("key must be a ModelPoolKey")
        if isinstance(self.max_concurrent_requests, bool) or not isinstance(self.max_concurrent_requests, int):
            raise ValueError("max_concurrent_requests must be an integer")
        if self.max_concurrent_requests < 1:
            raise ValueError("max_concurrent_requests must be a positive integer")
        if (
            isinstance(self.base_cooldown_seconds, bool)
            or isinstance(self.max_cooldown_seconds, bool)
            or self.base_cooldown_seconds <= 0
            or self.max_cooldown_seconds < self.base_cooldown_seconds
        ):
            raise ValueError("cooldown bounds must be positive and max >= base")


@dataclass(frozen=True, slots=True)
class ModelPoolSnapshot:
    key: ModelPoolKey
    in_flight: int
    max_concurrent_requests: int
    consecutive_rate_limits: int
    cooldown_remaining_seconds: float

    @property
    def available(self) -> bool:
        return self.in_flight < self.max_concurrent_requests and self.cooldown_remaining_seconds <= 0


@dataclass(slots=True)
class _PoolState:
    in_flight: int = 0
    consecutive_rate_limits: int = 0
    cooldown_until: float = 0.0


class ModelPoolManager:
    """Thread-safe per-(provider, model, quota scope) admission and cooldown."""

    def __init__(
        self,
        configs: tuple[ModelPoolConfig, ...] | list[ModelPoolConfig],
        *,
        monotonic: Callable[[], float] = time.monotonic,
        jitter: Callable[[float], float] | None = None,
    ):
        config_map = {item.key: item for item in configs}
        if len(config_map) != len(configs):
            raise ValueError("model pool keys must be unique")
        if not config_map:
            raise ValueError("at least one model pool must be configured")
        self._configs: Mapping[ModelPoolKey, ModelPoolConfig] = dict(config_map)
        self._states = {key: _PoolState() for key in config_map}
        self._clock = monotonic
        self._jitter = jitter or (lambda maximum: random.uniform(0.0, maximum))
        self._lock = threading.RLock()

    def _config(self, key: ModelPoolKey) -> ModelPoolConfig:
        try:
            return self._configs[key]
        except KeyError as exc:
            raise ModelPoolConfigurationError(
                "no explicit pool is configured for this provider/model/quota scope"
            ) from exc

    def is_available(self, key: ModelPoolKey) -> bool:
        config = self._config(key)
        with self._lock:
            state = self._states[key]
            return (
                state.in_flight < config.max_concurrent_requests
                and state.cooldown_until <= self._clock()
            )

    def readiness_check(self, key: ModelPoolKey) -> Callable[[], bool]:
        """Return a registry readiness callback for this exact model pool."""
        self._config(key)
        return lambda: self.is_available(key)

    def acquire(self, key: ModelPoolKey) -> None:
        config = self._config(key)
        with self._lock:
            state = self._states[key]
            now = self._clock()
            if state.cooldown_until > now:
                raise ModelPoolUnavailable(
                    "model pool is cooling down",
                    retry_after_seconds=state.cooldown_until - now,
                )
            if state.in_flight >= config.max_concurrent_requests:
                raise ModelPoolUnavailable("model pool concurrency limit reached")
            state.in_flight += 1

    def release(self, key: ModelPoolKey) -> None:
        self._config(key)
        with self._lock:
            state = self._states[key]
            if state.in_flight <= 0:
                raise ModelPoolError("model pool release has no matching acquisition")
            state.in_flight -= 1

    def record_rate_limit(
        self, key: ModelPoolKey, *, retry_after_seconds: float | None = None,
    ) -> float:
        config = self._config(key)
        with self._lock:
            state = self._states[key]
            state.consecutive_rate_limits += 1
            if retry_after_seconds is None:
                exponent = min(state.consecutive_rate_limits - 1, 20)
                ceiling = min(
                    config.max_cooldown_seconds,
                    config.base_cooldown_seconds * (2 ** exponent),
                )
                jitter = max(0.0, min(float(self._jitter(ceiling * 0.2)), ceiling * 0.2))
                delay = min(config.max_cooldown_seconds, ceiling + jitter)
            else:
                delay = min(config.max_cooldown_seconds, max(0.0, float(retry_after_seconds)))
            state.cooldown_until = max(state.cooldown_until, self._clock() + delay)
            return max(0.0, state.cooldown_until - self._clock())

    def record_success(self, key: ModelPoolKey) -> None:
        self._config(key)
        with self._lock:
            state = self._states[key]
            # Do not erase a concurrent request's newer 429 cooldown.
            if state.cooldown_until <= self._clock():
                state.consecutive_rate_limits = 0

    def snapshot(self, key: ModelPoolKey) -> ModelPoolSnapshot:
        config = self._config(key)
        with self._lock:
            state = self._states[key]
            return ModelPoolSnapshot(
                key=key,
                in_flight=state.in_flight,
                max_concurrent_requests=config.max_concurrent_requests,
                consecutive_rate_limits=state.consecutive_rate_limits,
                cooldown_remaining_seconds=max(0.0, state.cooldown_until - self._clock()),
            )


class PooledModelAdapter:
    """Wrap a ModelAdapter with a dedicated model pool.

    Configure ModelAdapterRegistration.readiness_check with
    pool_manager.readiness_check(key), so the router can skip a cooling-down
    model and consider the next explicitly configured eligible route target.
    """

    def __init__(self, adapter: ModelAdapter, pool_manager: ModelPoolManager, key: ModelPoolKey):
        if not callable(getattr(adapter, "generate", None)):
            raise TypeError("adapter must implement generate")
        self._adapter = adapter
        self._pool_manager = pool_manager
        self._key = key
        pool_manager._config(key)

    async def assert_target(self, binding: ModelExecutionTargetBinding) -> bool:
        if (binding.provider_id, binding.model_id) != (self._key.provider_id, self._key.model_id):
            return False
        if binding.quota_scope_id is not None and binding.quota_scope_id != self._key.quota_scope_id:
            return False
        if not self._pool_manager.is_available(self._key):
            return False
        return await self._adapter.assert_target(binding)

    async def generate(
        self, request: ModelRequest, *, execution_context: AgentExecutionContext,
    ) -> ModelResponse:
        binding = request.target_binding
        if binding is None or (binding.provider_id, binding.model_id) != (
            self._key.provider_id, self._key.model_id,
        ):
            raise ModelPoolConfigurationError("request target does not match this model pool")
        if binding.quota_scope_id is not None and binding.quota_scope_id != self._key.quota_scope_id:
            raise ModelPoolConfigurationError("request target quota scope does not match this model pool")
        self._pool_manager.acquire(self._key)
        try:
            response = await self._adapter.generate(request, execution_context=execution_context)
        except ModelRateLimitError as exc:
            self._pool_manager.record_rate_limit(
                self._key, retry_after_seconds=exc.retry_after_seconds,
            )
            raise
        else:
            self._pool_manager.record_success(self._key)
            return response
        finally:
            self._pool_manager.release(self._key)

    async def cancel(self, attempt_id: str) -> ModelCancellationAcknowledgement:
        return await self._adapter.cancel(attempt_id)
