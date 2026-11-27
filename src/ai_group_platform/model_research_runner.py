"""One-shot supervised entry point for public model-source research.

This command never starts a background loop. Network retrieval requires both
an explicit --execute flag and AI_GROUP_MODEL_RESEARCH_ENABLED=true.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
import sqlite3
import sys

from .contracts import EventContractRegistry
from .runtime import PlatformRuntime


@dataclass(frozen=True, slots=True)
class ModelResearchRunSummary:
    sources_registered: int
    schedules_registered: int
    executed: bool
    events_published: int = 0
    events_claimed: int = 0
    events_acknowledged: int = 0
    events_retried: int = 0

    def as_dict(self) -> dict[str, object]:
        return {
            "sources_registered": self.sources_registered,
            "schedules_registered": self.schedules_registered,
            "executed": self.executed,
            "events_published": self.events_published,
            "events_claimed": self.events_claimed,
            "events_acknowledged": self.events_acknowledged,
            "events_retried": self.events_retried,
        }


def run_model_research_once(
    connection: sqlite3.Connection,
    *,
    actor_id: str,
    business_id: str,
    now: datetime | None = None,
    execute: bool = False,
    fetcher=None,
    consumer_name: str = "model-research-runner",
) -> ModelResearchRunSummary:
    """Configure persistent schedules and optionally execute one bounded cycle."""
    instant = now or datetime.now(timezone.utc)
    runtime = PlatformRuntime(
        connection,
        consumer_name=consumer_name,
        contracts=EventContractRegistry(),
        handlers={},
    )
    sources, schedules = runtime.configure_official_model_research(
        actor_id=actor_id,
        business_id=business_id,
        first_run_at=instant,
        fetcher=fetcher,
    )
    if not execute:
        return ModelResearchRunSummary(
            sources_registered=len(sources),
            schedules_registered=len(schedules),
            executed=False,
        )
    scheduled, delivered = runtime.run_model_research_cycle(now=instant)
    return ModelResearchRunSummary(
        sources_registered=len(sources),
        schedules_registered=len(schedules),
        executed=True,
        events_published=scheduled.events_published,
        events_claimed=delivered.claimed,
        events_acknowledged=delivered.acknowledged,
        events_retried=delivered.retried,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-group-model-research",
        description="Run one bounded cycle of allowlisted public model-source checks.",
    )
    parser.add_argument(
        "--database",
        default=os.environ.get("AI_GROUP_DATABASE_PATH"),
        help="persistent SQLite database path (or AI_GROUP_DATABASE_PATH)",
    )
    parser.add_argument(
        "--actor-id",
        default=os.environ.get(
            "AI_GROUP_MODEL_RESEARCH_ACTOR", "system:model-research-runner"
        ),
    )
    parser.add_argument(
        "--business-id",
        default=os.environ.get("AI_GROUP_MODEL_RESEARCH_BUSINESS_ID", "AI-GROUP"),
    )
    parser.add_argument(
        "--consumer-name",
        default=os.environ.get(
            "AI_GROUP_MODEL_RESEARCH_CONSUMER", "model-research-runner"
        ),
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="perform due HTTPS source checks; requires AI_GROUP_MODEL_RESEARCH_ENABLED=true",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if not args.database:
        parser.error("--database or AI_GROUP_DATABASE_PATH is required")
    if args.execute and os.environ.get("AI_GROUP_MODEL_RESEARCH_ENABLED", "").lower() != "true":
        parser.error("--execute requires AI_GROUP_MODEL_RESEARCH_ENABLED=true")

    connection = sqlite3.connect(args.database, timeout=30)
    try:
        summary = run_model_research_once(
            connection,
            actor_id=args.actor_id,
            business_id=args.business_id,
            execute=args.execute,
            consumer_name=args.consumer_name,
        )
        print(json.dumps(summary.as_dict(), sort_keys=True))
        return 0
    except Exception as exc:
        # Avoid emitting response bodies, URLs with query strings, or transport details.
        print(json.dumps({
            "status": "error",
            "error_type": type(exc).__name__,
        }, sort_keys=True), file=sys.stderr)
        return 1
    finally:
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
