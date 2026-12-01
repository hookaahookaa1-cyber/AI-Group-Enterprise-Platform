"""Versioned, provider-neutral adapter registry for TIA model routing.

This increment supports deterministic local/free adapters only. Paid targets are
intentionally excluded until Issue #455 defines and implements verifiable
provider-receipt authenticity and production-grade approval/persistence controls.
"""
from __future__ import annotations

import asyncio
from contextvars import ContextVar, copy_context
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import inspect
import json
from types import MappingProxyType
from typing import Callable, Mapping, Sequence
from weakref import WeakKeyDictionary

from .execution import AgentExecutionContext, AgentExecutor
from .model_invocation_ledger import ModelInvocationLedger
from .model_routing import ConfiguredModelRouter, DataClassification, ModelSelection, ModelTarget, ModelTier
from .model_runtime import (
    LLMRoleExecutor, ModelAdapter, ModelCancellationAcknowledgement,
    ModelExecutionTargetBinding, ModelRequest, ModelResponse, PromptRegistry,
    StructuredOutputValidator,
)


MODEL_ADAPTER_CLEANUP_TIMEOUT_SECONDS = 1.0
_ACTIVE_MODEL_ATTEMPT: ContextVar[str | None] = ContextVar("active_model_attempt", default=None)


class _AdapterTaskFactoryTracker:
    _trackers: WeakKeyDictionary = WeakKeyDictionary()

    @classmethod
    def acquire(cls, loop: asyncio.AbstractEventLoop) -> "_AdapterTaskFactoryTracker":
        tracker = cls._trackers.get(loop)
        if tracker is None:
            tracker = cls(loop)
            cls._trackers[loop] = tracker
        tracker._references += 1
        return tracker

    def __init__(self, loop: asyncio.AbstractEventLoop):
        self.loop = loop
        self.previous_factory = loop.get_task_factory()
        self._references = 0
        self._tasks: dict[str, set[asyncio.Task]] = {}
        self._previous_accepts_context = False
        if self.previous_factory is not None:
            try:
                self._previous_accepts_context = "context" in inspect.signature(
                    self.previous_factory,
                ).parameters
            except (TypeError, ValueError):
                self._previous_accepts_context = False
        self._factory = self._create_task
        loop.set_task_factory(self._factory)

    def _create_task(self, loop, coroutine, context=None):
        task_context = context if context is not None else copy_context()
        if self.previous_factory is None:
            task = asyncio.tasks.Task(coroutine, loop=loop, context=task_context)
        elif self._previous_accepts_context:
            task = self.previous_factory(loop, coroutine, context=task_context)
        else:
            task = self.previous_factory(loop, coroutine)
        attempt_id = task_context.get(_ACTIVE_MODEL_ATTEMPT)
        if attempt_id is not None:
            self._tasks.setdefault(attempt_id, set()).add(task)

            def finished(completed: asyncio.Task) -> None:
                group = self._tasks.get(attempt_id)
                if group is not None:
                    group.discard(completed)
                    if not group:
                        self._tasks.pop(attempt_id, None)
                self._restore_if_unused()

            task.add_done_callback(finished)
        return task

    def tasks_for(self, attempt_id: str) -> tuple[asyncio.Task, ...]:
        return tuple(task for task in self._tasks.get(attempt_id, ()) if not task.done())

    def release(self) -> None:
        self._references -= 1
        self._restore_if_unused()

    def _restore_if_unused(self) -> None:
        if self._references == 0 and not self._tasks:
            if self.loop.get_task_factory() is self._factory:
                self.loop.set_task_factory(self.previous_factory)
            self._trackers.pop(self.loop, None)


class ModelAdapterRegistryError(RuntimeError):
    """Raised when a selected route has no compatible registered adapter."""


class ModelAdapterExecutionTimeout(TimeoutError):
    """Raised when a model adapter does not finish before its request deadline."""


@dataclass(frozen=True, slots=True)
class ModelAdapterRegistration:
    provider_id: str
    contract_version: str
    adapter: ModelAdapter
    supported_model_ids: tuple[str, ...]
    capabilities: tuple[str, ...] = ("structured_output",)
    readiness_check: Callable[[], bool] | None = None

    def __post_init__(self) -> None:
        for name, value in (("provider_id", self.provider_id), ("contract_version", self.contract_version)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        models, capabilities = tuple(self.supported_model_ids), tuple(self.capabilities)
        if not models or any(not isinstance(item, str) or not item.strip() for item in models):
            raise ValueError("adapter registration must declare supported model IDs")
        if len(set(models)) != len(models):
            raise ValueError("supported model IDs must be unique")
        if not capabilities or any(not isinstance(item, str) or not item.strip() for item in capabilities):
            raise ValueError("adapter capabilities must be explicit")
        if len(set(capabilities)) != len(capabilities):
            raise ValueError("adapter capabilities must be unique")
        for method_name in ("generate", "assert_target", "cancel"):
            method = getattr(self.adapter, method_name, None)
            if not callable(method) or not inspect.iscoroutinefunction(method):
                raise TypeError(f"adapter must implement async {method_name}(...)")
        if self.readiness_check is not None and not callable(self.readiness_check):
            raise TypeError("readiness_check must be callable when provided")
        object.__setattr__(self, "supported_model_ids", models)
        object.__setattr__(self, "capabilities", capabilities)


class ModelProviderAdapterRegistry:
    """Immutable registry snapshot; replace the snapshot to change adapters."""

    def __init__(self, registrations: Sequence[ModelAdapterRegistration] = ()):
        items = tuple(registrations)
        keys = [(item.provider_id, item.contract_version) for item in items]
        if len(set(keys)) != len(keys):
            raise ValueError("provider and contract-version registrations must be unique")
        self._registrations: Mapping[tuple[str, str], ModelAdapterRegistration] = MappingProxyType({
            (item.provider_id, item.contract_version): item for item in items
        })

    def resolve(self, target: ModelTarget) -> ModelAdapterRegistration:
        if not target.enabled:
            raise ModelAdapterRegistryError("disabled model targets cannot be resolved")
        if target.tier == ModelTier.PAID:
            raise ModelAdapterRegistryError("paid targets are disabled in the routed execution path")
        registration = self._registrations.get((target.provider_id, target.adapter_contract_version))
        if registration is None:
            raise ModelAdapterRegistryError("selected provider has no adapter registered for the required contract version")
        if target.model_id not in registration.supported_model_ids:
            raise ModelAdapterRegistryError("selected model is not declared by the registered provider adapter")
        if "structured_output" not in registration.capabilities:
            raise ModelAdapterRegistryError("registered provider adapter lacks required structured_output capability")
        if registration.readiness_check is None:
            raise ModelAdapterRegistryError("registered provider adapter has no readiness check")
        try:
            ready = registration.readiness_check()
        except Exception as exc:
            raise ModelAdapterRegistryError("provider readiness check failed") from exc
        if ready is not True:
            raise ModelAdapterRegistryError("provider adapter is not ready")
        return registration

    def available_target_ids(self, targets: Sequence[ModelTarget]) -> tuple[str, ...]:
        available = []
        for target in targets:
            try:
                self.resolve(target)
            except ModelAdapterRegistryError:
                continue
            available.append(target.target_id)
        return tuple(sorted(available))

    def with_registration(self, registration: ModelAdapterRegistration) -> "ModelProviderAdapterRegistry":
        items = [item for key, item in self._registrations.items()
                 if key != (registration.provider_id, registration.contract_version)]
        items.append(registration)
        return ModelProviderAdapterRegistry(items)


class _TargetBoundAdapter:
    def __init__(
        self, registration: ModelAdapterRegistration, binding: ModelExecutionTargetBinding,
        *, ledger: ModelInvocationLedger, attempt_id: str, task_idempotency_key: str,
        pending_tasks: set[asyncio.Task],
    ):
        self._registration, self._binding = registration, binding
        self._ledger, self._attempt_id = ledger, attempt_id
        self._task_idempotency_key = task_idempotency_key
        self._pending_tasks = pending_tasks
        self._task_tracker: _AdapterTaskFactoryTracker | None = None

    def _track(self, task: asyncio.Task) -> None:
        self._pending_tasks.add(task)

        def finished(completed: asyncio.Task) -> None:
            self._pending_tasks.discard(completed)
            try:
                completed.exception()
            except asyncio.CancelledError:
                pass

        task.add_done_callback(finished)

    @staticmethod
    def _provider_request_id(response: object) -> str | None:
        if not isinstance(response, ModelResponse):
            return None
        request_id = response.usage_metadata.get("provider_request_id")
        if request_id is None and response.usage_receipt is not None:
            request_id = response.usage_receipt.provider_request_id
        return request_id if isinstance(request_id, str) and request_id.strip() else None

    async def _stop_generation(self, task: asyncio.Task) -> tuple[bool, BaseException | None]:
        async def cancel_adapter():
            token = _ACTIVE_MODEL_ATTEMPT.set(self._attempt_id)
            try:
                return await self._registration.adapter.cancel(self._attempt_id)
            finally:
                _ACTIVE_MODEL_ATTEMPT.reset(token)

        cancellation_task = asyncio.create_task(cancel_adapter())
        self._track(cancellation_task)
        done, _ = await asyncio.wait(
            (cancellation_task,), timeout=MODEL_ADAPTER_CLEANUP_TIMEOUT_SECONDS,
        )
        acknowledgement = None
        cleanup_error = None
        if cancellation_task in done:
            try:
                acknowledgement = cancellation_task.result()
                if not isinstance(acknowledgement, ModelCancellationAcknowledgement):
                    raise ModelAdapterRegistryError("adapter returned an invalid cancellation acknowledgement")
            except BaseException as exc:
                cleanup_error = exc
        else:
            cancellation_task.cancel()

        task.cancel()
        stopped, _ = await asyncio.wait((task,), timeout=MODEL_ADAPTER_CLEANUP_TIMEOUT_SECONDS)
        if task in stopped:
            try:
                task.result()
            except BaseException:
                pass
        children = (
            tuple(child for child in self._task_tracker.tasks_for(self._attempt_id) if child is not task)
            if self._task_tracker else ()
        )
        for child in children:
            child.cancel()
            self._track(child)
        children_stopped = True
        if children:
            stopped_children, _ = await asyncio.wait(
                children, timeout=MODEL_ADAPTER_CLEANUP_TIMEOUT_SECONDS,
            )
            children_stopped = len(stopped_children) == len(children)
        confirmed_not_executed = (
            task.cancelled()
            and acknowledgement is not None
            and acknowledgement.cancellation_acknowledged
            and acknowledgement.confirmed_not_executed
            and children_stopped
        )
        return confirmed_not_executed, cleanup_error

    async def _record_interruption(self, task: asyncio.Task, *, code: str) -> tuple[bool, BaseException | None]:
        confirmed_not_executed, cleanup_error = await self._stop_generation(task)
        if confirmed_not_executed:
            self._ledger.mark_cancelled_not_executed(
                self._attempt_id, failure_code=code,
            )
        else:
            response = None
            if task.done() and not task.cancelled():
                try:
                    response = task.result()
                except BaseException:
                    pass
            self._ledger.mark_outcome_uncertain(
                self._attempt_id, failure_code=code,
                provider_request_id=self._provider_request_id(response),
            )
        return confirmed_not_executed, cleanup_error

    async def generate(self, request: ModelRequest) -> ModelResponse:
        bound_request = replace(
            request,
            target_binding=self._binding,
            attempt_id=self._attempt_id,
            idempotency_key=self._task_idempotency_key,
        )
        try:
            accepted = await self._registration.adapter.assert_target(self._binding)
            if accepted is not True:
                raise ModelAdapterRegistryError("adapter rejected the configured execution target")
            if self._registration.readiness_check is None or self._registration.readiness_check() is not True:
                raise ModelAdapterRegistryError("provider readiness changed before adapter invocation")
        except BaseException:
            self._ledger.mark_pre_execution_failure(
                self._attempt_id, failure_code="TARGET_ASSERTION_OR_READINESS_FAILED",
            )
            raise

        remaining = (bound_request.deadline_at - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0:
            self._ledger.mark_pre_execution_failure(
                self._attempt_id, failure_code="DEADLINE_EXPIRED_BEFORE_INVOCATION",
            )
            raise ModelAdapterExecutionTimeout("model request deadline expired before adapter invocation")

        self._ledger.mark_execution_started(self._attempt_id)
        tracker = _AdapterTaskFactoryTracker.acquire(asyncio.get_running_loop())
        self._task_tracker = tracker

        async def invoke_adapter():
            return await self._registration.adapter.generate(bound_request)

        generation_context = copy_context()
        generation_context.run(_ACTIVE_MODEL_ATTEMPT.set, self._attempt_id)
        generation = asyncio.create_task(invoke_adapter(), context=generation_context)
        self._track(generation)
        try:
            done, _ = await asyncio.wait((generation,), timeout=remaining)
            if generation not in done:
                _, cleanup_error = await self._record_interruption(
                    generation, code="MODEL_REQUEST_DEADLINE_EXCEEDED",
                )
                timeout = ModelAdapterExecutionTimeout(
                    "model adapter exceeded its deadline; provider outcome may require reconciliation"
                )
                if cleanup_error is not None:
                    raise timeout from cleanup_error
                raise timeout
            try:
                response = generation.result()
            except Exception as exc:
                _, cleanup_error = await self._record_interruption(
                    generation, code="ADAPTER_EXECUTION_FAILED",
                )
                if cleanup_error is not None:
                    exc.add_note(f"adapter cancellation cleanup also failed: {cleanup_error!r}")
                raise
            detached = self._task_tracker.tasks_for(self._attempt_id)
            if detached:
                _, cleanup_error = await self._record_interruption(
                    generation, code="ADAPTER_LEFT_BACKGROUND_WORK",
                )
                error = ModelAdapterRegistryError(
                    "provider adapter returned while detached background work was still active"
                )
                if cleanup_error is not None:
                    raise error from cleanup_error
                raise error
            request_id = self._provider_request_id(response)
            self._ledger.mark_completed(self._attempt_id, provider_request_id=request_id)
            if datetime.now(timezone.utc) >= bound_request.deadline_at:
                raise ModelAdapterExecutionTimeout(
                    "model adapter completed after its deadline; completed invocation cannot be retried blindly"
                )
        except asyncio.CancelledError:
            _, cleanup_error = await self._record_interruption(
                generation, code="MODEL_EXECUTION_CANCELLED",
            )
            if cleanup_error is not None:
                raise asyncio.CancelledError() from cleanup_error
            raise
        finally:
            tracker.release()

        if not isinstance(response, ModelResponse):
            raise ModelAdapterRegistryError("provider adapter returned an invalid response")
        if response.provider_id != self._binding.provider_id:
            raise ModelAdapterRegistryError("provider response identity does not match selected target")
        if response.model_id != self._binding.model_id:
            raise ModelAdapterRegistryError("model response identity does not match selected target")
        return response


class RoutedLLMRoleExecutor(AgentExecutor):
    """Resolve the configured route per task and bind it to one registered adapter."""

    def __init__(self, *, router: ConfiguredModelRouter, registry: ModelProviderAdapterRegistry,
                 validator: StructuredOutputValidator, prompts: PromptRegistry,
                 invocation_ledger: ModelInvocationLedger):
        if invocation_ledger is None:
            raise ValueError("a durable model invocation ledger is required")
        self.router, self.registry = router, registry
        self.validator, self.prompts = validator, prompts
        self.invocation_ledger = invocation_ledger
        self._pending_adapter_tasks: set[asyncio.Task] = set()

    async def run(self, context: AgentExecutionContext):
        prompt = self.prompts.get(context.role.role_id)
        try:
            classification = DataClassification(prompt.data_classification)
        except ValueError as exc:
            raise ModelAdapterRegistryError("prompt data classification is not recognized by model routing") from exc
        targets = self.router.list_targets()
        available = self.registry.available_target_ids(targets)
        selection: ModelSelection = self.router.select(
            context.role.role_id, data_classification=classification,
            available_target_ids=available,
        )
        registration = self.registry.resolve(selection.target)
        configuration = json.dumps({
            "target_id": selection.target.target_id,
            "provider_id": selection.target.provider_id,
            "model_id": selection.target.model_id,
            "contract_version": registration.contract_version,
            "capabilities": registration.capabilities,
            "tier": selection.target.tier.value,
            "allowed_classifications": sorted(item.value for item in selection.target.allowed_classifications),
        }, sort_keys=True, separators=(",", ":"), allow_nan=False)
        binding = ModelExecutionTargetBinding(
            target_id=selection.target.target_id,
            provider_id=selection.target.provider_id,
            model_id=selection.target.model_id,
            contract_version=registration.contract_version,
            capabilities=registration.capabilities,
            configuration_identity=hashlib.sha256(configuration.encode("utf-8")).hexdigest(),
        )
        attempt = self.invocation_ledger.create_attempt(
            task_id=context.task.task_id,
            task_idempotency_key=context.task.idempotency_key,
            provider_id=selection.target.provider_id,
            model_id=selection.target.model_id,
            contract_version=registration.contract_version,
            target_id=selection.target.target_id,
            correlation_id=context.task.correlation_id,
        )
        adapter = _TargetBoundAdapter(
            registration, binding, ledger=self.invocation_ledger,
            attempt_id=attempt.attempt_id, task_idempotency_key=context.task.idempotency_key,
            pending_tasks=self._pending_adapter_tasks,
        )
        result = await LLMRoleExecutor(adapter, self.validator, self.prompts).run(context)
        metadata = dict(result.usage_metadata or {})
        metadata.update({
            "model_target_id": selection.target.target_id,
            "model_route_position": selection.route_position,
            "adapter_contract_version": registration.contract_version,
            "adapter_provider_id": registration.provider_id,
            "model_invocation_attempt_id": attempt.attempt_id,
            "task_idempotency_key": context.task.idempotency_key,
        })
        return replace(result, usage_metadata=metadata)
