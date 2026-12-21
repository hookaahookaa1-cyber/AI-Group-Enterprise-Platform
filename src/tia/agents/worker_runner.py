"""Portable TIA worker process entrypoint with batch-boundary shutdown.

The configured factory must return an object exposing ``worker.run_once`` and
``close``. It owns persistence, Foundation identity, authorization, audit sinks
and adapters. This module creates none of those dependencies.
"""
from __future__ import annotations

import asyncio
import inspect
import logging
import os
import signal
from typing import Any

from ai_group_platform.runtime_entrypoints import RuntimeConfigurationError, env_float, env_int, load_factory
from ai_group_platform.structured_logging import configure_json_logging

logger = logging.getLogger("tia.worker")


def validate_managed_runtime(runtime: Any) -> tuple[Any, Any]:
    worker = getattr(runtime, "worker", None)
    close = getattr(runtime, "close", None)
    if worker is None or not callable(getattr(worker, "run_once", None)):
        raise RuntimeConfigurationError("TIA worker factory must return an object with worker.run_once")
    if not callable(close):
        raise RuntimeConfigurationError("TIA worker factory result must provide close() for resource cleanup")
    return worker, close


async def _close_invalid_runtime(runtime: Any) -> None:
    """Best-effort cleanup without replacing the original contract error."""
    close = getattr(runtime, "close", None)
    if not callable(close):
        return
    try:
        result = close()
        if inspect.isawaitable(result):
            await result
    except Exception:
        logger.error(
            "worker runtime cleanup failed after contract rejection",
            extra={"event": "tia.worker.runtime.cleanup_failed", "outcome": "error"},
            exc_info=True,
        )


async def run_worker_loop(
    runtime: Any,
    stop_event: asyncio.Event,
    *,
    worker_id: str,
    batch_size: int,
    poll_seconds: float,
    supervisor_id: str | None = None,
) -> None:
    try:
        worker, close = validate_managed_runtime(runtime)
    except Exception:
        await _close_invalid_runtime(runtime)
        raise
    try:
        if supervisor_id is not None and batch_size != 1:
            raise RuntimeConfigurationError("durable supervisor claim intents require AI_GROUP_WORKER_BATCH_SIZE=1")
        while not stop_event.is_set():
            if supervisor_id is None:
                summary = await worker.run_once(limit=batch_size, worker_id=worker_id)
            else:
                summary = await worker.run_once(
                    limit=batch_size, worker_id=worker_id, supervisor_id=supervisor_id,
                )
            claimed = getattr(summary, "claimed", None)
            if isinstance(claimed, bool) or not isinstance(claimed, int) or claimed < 0:
                raise RuntimeConfigurationError("TIA worker batch result has an invalid claimed count")
            logger.info(
                "worker batch completed",
                extra={
                    "event": "tia.worker.batch.completed",
                    "outcome": "completed",
                    "claimed": claimed,
                    "succeeded": getattr(summary, "succeeded", None),
                    "retried": getattr(summary, "retried", None),
                    "dead_lettered": getattr(summary, "dead_lettered", None),
                    "incident_projection_scopes": getattr(summary, "incident_projection_scopes", 0),
                    "incident_projection_examined": getattr(summary, "incident_projection_examined", 0),
                    "incident_projection_projected": getattr(summary, "incident_projection_projected", 0),
                    "incident_projection_failed": getattr(summary, "incident_projection_failed", 0),
                    "incident_projection_skipped": getattr(summary, "incident_projection_skipped", 0),
                },
            )
            if claimed == 0 and not stop_event.is_set():
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=poll_seconds)
                except asyncio.TimeoutError:
                    pass
    except BaseException:
        # Preserve the primary batch failure or cancellation. Cleanup failures
        # are observable, but must not replace the exception already in flight.
        try:
            result = close()
            if inspect.isawaitable(result):
                await result
        except Exception:
            logger.error(
                "worker runtime cleanup failed while handling a primary error",
                extra={"event": "tia.worker.runtime.cleanup_failed", "outcome": "error"},
                exc_info=True,
            )
        raise
    else:
        result = close()
        if inspect.isawaitable(result):
            await result


async def _serve(runtime: Any, *, worker_id: str, batch_size: int, poll_seconds: float, supervisor_id: str | None = None) -> None:
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(signum, stop_event.set)
        except (NotImplementedError, RuntimeError):
            signal.signal(signum, lambda _signum, _frame: loop.call_soon_threadsafe(stop_event.set))
    await run_worker_loop(
        runtime, stop_event, worker_id=worker_id,
        batch_size=batch_size, poll_seconds=poll_seconds,
        supervisor_id=supervisor_id,
    )


def main() -> int:
    configure_json_logging(os.environ.get("AI_GROUP_LOG_LEVEL", "INFO"))
    worker_id = os.environ.get("AI_GROUP_WORKER_ID", "").strip()
    if not worker_id or len(worker_id) > 160:
        raise RuntimeConfigurationError("AI_GROUP_WORKER_ID must be set to a non-empty value <=160 characters")
    supervisor_id = os.environ.get("AI_GROUP_TIA_WORKER_SUPERVISOR_ID", "").strip() or None
    if supervisor_id is not None and len(supervisor_id) > 128:
        raise RuntimeConfigurationError("AI_GROUP_TIA_WORKER_SUPERVISOR_ID must be <=128 characters")
    batch_size = env_int(
        "AI_GROUP_WORKER_BATCH_SIZE", os.environ.get("AI_GROUP_WORKER_BATCH_SIZE"),
        default=1, minimum=1, maximum=100,
    )
    poll_seconds = env_float(
        "AI_GROUP_WORKER_POLL_SECONDS", os.environ.get("AI_GROUP_WORKER_POLL_SECONDS"),
        default=2.0, minimum=0.1, maximum=300.0,
    )
    factory = load_factory(
        os.environ.get("AI_GROUP_TIA_WORKER_FACTORY"),
        setting_name="AI_GROUP_TIA_WORKER_FACTORY",
    )
    runtime = factory()
    try:
        validate_managed_runtime(runtime)
    except Exception:
        close = getattr(runtime, "close", None)
        if callable(close):
            try:
                result = close()
                if inspect.isawaitable(result):
                    asyncio.run(result)
            except Exception:
                logger.error(
                    "worker factory cleanup failed",
                    extra={"event": "tia.worker.factory.cleanup_failed", "outcome": "error"},
                )
        raise
    asyncio.run(_serve(
        runtime, worker_id=worker_id, batch_size=batch_size,
        poll_seconds=poll_seconds, supervisor_id=supervisor_id,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
