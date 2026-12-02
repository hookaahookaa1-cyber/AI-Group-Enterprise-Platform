"""Official-source registry and append-only observations for AI model research.

This module stores provenance and freshness metadata only. It performs no HTTP
requests, scraping, provider API calls, or automatic model-catalogue updates.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json
import re
import sqlite3
from typing import Mapping
from urllib.parse import urlparse


class ModelResearchSourceError(RuntimeError):
    pass


class ModelResearchSourceConflict(ModelResearchSourceError):
    pass


class ModelResearchSourceNotFound(ModelResearchSourceError):
    pass


class ObservationOutcome(StrEnum):
    SUCCESS = "success"
    NOT_MODIFIED = "not_modified"
    FAILED = "failed"


class SourceFreshnessStatus(StrEnum):
    FRESH = "fresh"
    STALE = "stale"
    NEVER_CHECKED = "never_checked"
    CHECK_FAILED = "check_failed"
    DISABLED = "disabled"


def _utc(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _iso(value: datetime) -> str:
    return _utc(value, "timestamp").isoformat(timespec="microseconds")


def _required_text(value: str, name: str, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ValueError(f"{name} must be non-empty text <= {maximum} characters")
    return value.strip()


@dataclass(frozen=True, slots=True)
class ModelResearchSource:
    source_id: str
    provider_id: str
    label: str
    url: str
    publisher: str
    source_kind: str
    check_interval_seconds: int
    freshness_ttl_seconds: int
    enabled: bool = True

    def __post_init__(self) -> None:
        for name in ("source_id", "provider_id", "label", "publisher", "source_kind"):
            _required_text(getattr(self, name), name, 160 if name in {"source_id", "provider_id"} else 200)
        if self.source_kind not in {"model_catalog", "pricing", "release_notes", "policy", "quota", "status"}:
            raise ValueError("source_kind must identify an approved research source category")
        parsed = urlparse(self.url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("source URL must be an absolute HTTPS URL without embedded credentials")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ValueError("source URL contains an invalid port") from exc
        if port not in (None, 443):
            raise ValueError("source URL must use the standard HTTPS port")
        if parsed.fragment:
            raise ValueError("source URL must not contain a fragment")
        for name in ("check_interval_seconds", "freshness_ttl_seconds"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 60:
                raise ValueError(f"{name} must be an integer >= 60")
        if not isinstance(self.enabled, bool):
            raise ValueError("enabled must be boolean")


@dataclass(frozen=True, slots=True)
class ModelResearchSourceSnapshot:
    source: ModelResearchSource
    version: int
    recorded_at: datetime
    recorded_by: str
    change_reason: str


@dataclass(frozen=True, slots=True)
class ModelResearchObservation:
    observation_id: str
    source_id: str
    checked_at: datetime
    retrieved_at: datetime
    outcome: ObservationOutcome
    http_status: int | None = None
    etag: str | None = None
    last_modified: str | None = None
    content_sha256: str | None = None
    source_revision: str | None = None
    failure_code: str | None = None
    facts: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        _required_text(self.observation_id, "observation_id", 160)
        _required_text(self.source_id, "source_id", 160)
        checked = _utc(self.checked_at, "checked_at")
        retrieved = _utc(self.retrieved_at, "retrieved_at")
        if retrieved < checked:
            raise ValueError("retrieved_at cannot precede checked_at")
        if not isinstance(self.outcome, ObservationOutcome):
            raise ValueError("outcome must be an ObservationOutcome")
        if self.http_status is not None and (
            isinstance(self.http_status, bool) or not isinstance(self.http_status, int)
            or not 100 <= self.http_status <= 599
        ):
            raise ValueError("http_status must be an HTTP status integer")
        if self.content_sha256 is not None and re.fullmatch(r"[a-f0-9]{64}", self.content_sha256) is None:
            raise ValueError("content_sha256 must be a lowercase SHA-256 hex digest")
        for name in ("etag", "last_modified", "source_revision", "failure_code"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or len(value) > 500):
                raise ValueError(f"{name} must be text <= 500 characters or unknown")
        if self.outcome == ObservationOutcome.FAILED and not self.failure_code:
            raise ValueError("failed observations require a bounded failure_code")
        if self.outcome != ObservationOutcome.FAILED and self.failure_code is not None:
            raise ValueError("failure_code is only valid for failed observations")
        if self.outcome == ObservationOutcome.SUCCESS and (
            self.http_status is None or not 200 <= self.http_status < 300
        ):
            raise ValueError("successful observations require a 2xx HTTP status")
        if self.outcome == ObservationOutcome.NOT_MODIFIED:
            if self.http_status != 304:
                raise ValueError("not_modified observations require HTTP 304")
            if not self.etag and not self.last_modified:
                raise ValueError("not_modified observations require an ETag or Last-Modified validator")
        facts = dict(self.facts or {})
        try:
            encoded = json.dumps(facts, sort_keys=True, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("facts must be finite JSON data") from exc
        if len(encoded.encode("utf-8")) > 65536:
            raise ValueError("normalized facts exceed 64 KiB")
        object.__setattr__(self, "facts", facts)


@dataclass(frozen=True, slots=True)
class ModelResearchFreshness:
    source_id: str
    status: SourceFreshnessStatus
    latest_attempt: ModelResearchObservation | None
    latest_success: ModelResearchObservation | None
    age_seconds: int | None
    freshness_ttl_seconds: int


def _source_encode(source: ModelResearchSource) -> str:
    return json.dumps({
        "source_id": source.source_id,
        "provider_id": source.provider_id,
        "label": source.label,
        "url": source.url,
        "publisher": source.publisher,
        "source_kind": source.source_kind,
        "check_interval_seconds": source.check_interval_seconds,
        "freshness_ttl_seconds": source.freshness_ttl_seconds,
        "enabled": source.enabled,
    }, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _source_decode(payload: str) -> ModelResearchSource:
    return ModelResearchSource(**json.loads(payload))


def _observation_encode(item: ModelResearchObservation) -> str:
    return json.dumps({
        "observation_id": item.observation_id,
        "source_id": item.source_id,
        "checked_at": _iso(item.checked_at),
        "retrieved_at": _iso(item.retrieved_at),
        "outcome": item.outcome.value,
        "http_status": item.http_status,
        "etag": item.etag,
        "last_modified": item.last_modified,
        "content_sha256": item.content_sha256,
        "source_revision": item.source_revision,
        "failure_code": item.failure_code,
        "facts": dict(item.facts or {}),
    }, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _observation_decode(payload: str) -> ModelResearchObservation:
    item = json.loads(payload)
    item["checked_at"] = datetime.fromisoformat(item["checked_at"])
    item["retrieved_at"] = datetime.fromisoformat(item["retrieved_at"])
    item["outcome"] = ObservationOutcome(item["outcome"])
    return ModelResearchObservation(**item)


class SQLiteModelResearchSourceRegistry:
    """Versioned source definitions and immutable source-check observations."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("model research source registry initialization requires an idle connection")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_research_source_versions (
                source_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                source_json TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                recorded_by TEXT NOT NULL,
                change_reason TEXT NOT NULL,
                PRIMARY KEY(source_id, version)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_research_source_heads (
                source_id TEXT PRIMARY KEY,
                current_version INTEGER NOT NULL
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_research_observations (
                observation_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                checked_at TEXT NOT NULL,
                retrieved_at TEXT NOT NULL,
                outcome TEXT NOT NULL,
                observation_json TEXT NOT NULL
            )
        """)
        self.db.execute("""
            CREATE INDEX IF NOT EXISTS idx_model_research_observations_source_time
            ON ai_model_research_observations(source_id, retrieved_at DESC, observation_id)
        """)
        self.db.commit()

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose the exact transaction connection for UoW composition checks."""
        return self.db

    @staticmethod
    def _text(value: str, name: str) -> str:
        return _required_text(value, name)

    def current_version(self, source_id: str) -> int:
        key = self._text(source_id, "source_id")
        row = self.db.execute(
            "SELECT current_version FROM ai_model_research_source_heads WHERE source_id=?",
            (key,),
        ).fetchone()
        return int(row["current_version"]) if row else 0

    def save_source(
        self, source: ModelResearchSource, *, actor_id: str,
        change_reason: str, expected_version: int,
    ) -> ModelResearchSourceSnapshot:
        if not isinstance(source, ModelResearchSource):
            raise TypeError("source must be a ModelResearchSource")
        actor = self._text(actor_id, "actor_id")
        reason = self._text(change_reason, "change_reason")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        encoded = _source_encode(source)
        if self.db.in_transaction:
            raise RuntimeError("source save cannot start inside an active transaction")
        now = datetime.now(timezone.utc)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = self.current_version(source.source_id)
            if current != expected_version:
                raise ModelResearchSourceConflict(
                    f"source version changed; expected {expected_version}, current {current}"
                )
            version = current + 1
            self.db.execute(
                "INSERT INTO ai_model_research_source_versions VALUES (?,?,?,?,?,?)",
                (source.source_id, version, encoded, _iso(now), actor, reason),
            )
            self.db.execute(
                "INSERT INTO ai_model_research_source_heads VALUES (?,?) "
                "ON CONFLICT(source_id) DO UPDATE SET current_version=excluded.current_version",
                (source.source_id, version),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return self.get_source_version(source.source_id, version)

    def get_source_version(self, source_id: str, version: int) -> ModelResearchSourceSnapshot:
        key = self._text(source_id, "source_id")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")
        row = self.db.execute(
            "SELECT * FROM ai_model_research_source_versions WHERE source_id=? AND version=?",
            (key, version),
        ).fetchone()
        if row is None:
            raise ModelResearchSourceNotFound(f"{key}@{version}")
        return ModelResearchSourceSnapshot(
            source=_source_decode(row["source_json"]), version=row["version"],
            recorded_at=datetime.fromisoformat(row["recorded_at"]),
            recorded_by=row["recorded_by"], change_reason=row["change_reason"],
        )

    def get_current_source(self, source_id: str) -> ModelResearchSourceSnapshot:
        version = self.current_version(source_id)
        if version == 0:
            raise ModelResearchSourceNotFound(source_id)
        return self.get_source_version(source_id, version)

    def list_current_sources(self, *, enabled: bool | None = None, limit: int = 100) -> tuple[ModelResearchSourceSnapshot, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if enabled is not None and not isinstance(enabled, bool):
            raise ValueError("enabled must be boolean or None")
        rows = self.db.execute(
            "SELECT v.* FROM ai_model_research_source_versions v "
            "JOIN ai_model_research_source_heads h ON h.source_id=v.source_id AND h.current_version=v.version "
            "ORDER BY v.source_id LIMIT ?",
            (limit,),
        ).fetchall()
        snapshots = tuple(self.get_source_version(row["source_id"], row["version"]) for row in rows)
        return tuple(item for item in snapshots if enabled is None or item.source.enabled is enabled)

    def record_observation(self, observation: ModelResearchObservation) -> ModelResearchObservation:
        if not isinstance(observation, ModelResearchObservation):
            raise TypeError("observation must be a ModelResearchObservation")
        owns_transaction = not self.db.in_transaction
        encoded = _observation_encode(observation)
        if owns_transaction:
            self.db.execute("BEGIN IMMEDIATE")
        try:
            self.get_current_source(observation.source_id)
            if observation.outcome == ObservationOutcome.NOT_MODIFIED:
                prior_success = self.db.execute(
                    "SELECT 1 FROM ai_model_research_observations "
                    "WHERE source_id=? AND outcome IN (?,?) LIMIT 1",
                    (observation.source_id, ObservationOutcome.SUCCESS.value,
                     ObservationOutcome.NOT_MODIFIED.value),
                ).fetchone()
                if prior_success is None:
                    raise ValueError("HTTP 304 requires a previously stored successful source observation")
            self.db.execute(
                "INSERT INTO ai_model_research_observations VALUES (?,?,?,?,?,?)",
                (observation.observation_id, observation.source_id,
                 _iso(observation.checked_at), _iso(observation.retrieved_at),
                 observation.outcome.value, encoded),
            )
            if owns_transaction:
                self.db.commit()
        except Exception:
            if owns_transaction:
                self.db.rollback()
            raise
        return observation

    def get_observation(self, observation_id: str) -> ModelResearchObservation:
        key = self._text(observation_id, "observation_id")
        row = self.db.execute(
            "SELECT observation_json FROM ai_model_research_observations WHERE observation_id=?",
            (key,),
        ).fetchone()
        if row is None:
            raise ModelResearchSourceNotFound(key)
        return _observation_decode(row["observation_json"])

    def list_observations(self, source_id: str, *, limit: int = 100) -> tuple[ModelResearchObservation, ...]:
        key = self._text(source_id, "source_id")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.db.execute(
            "SELECT observation_json FROM ai_model_research_observations "
            "WHERE source_id=? ORDER BY retrieved_at DESC, observation_id LIMIT ?",
            (key, limit),
        ).fetchall()
        return tuple(_observation_decode(row["observation_json"]) for row in rows)

    def freshness(self, source_id: str, *, now: datetime | None = None) -> ModelResearchFreshness:
        snapshot = self.get_current_source(source_id)
        source = snapshot.source
        attempts = self.list_observations(source_id, limit=1)
        all_observations = self.db.execute(
            "SELECT observation_json FROM ai_model_research_observations "
            "WHERE source_id=? AND outcome IN (?,?) ORDER BY retrieved_at DESC, observation_id LIMIT 1",
            (source_id, ObservationOutcome.SUCCESS.value, ObservationOutcome.NOT_MODIFIED.value),
        ).fetchone()
        latest_success = _observation_decode(all_observations["observation_json"]) if all_observations else None
        latest_attempt = attempts[0] if attempts else None
        if not source.enabled:
            status = SourceFreshnessStatus.DISABLED
        elif latest_attempt is None:
            status = SourceFreshnessStatus.NEVER_CHECKED
        elif latest_attempt.outcome == ObservationOutcome.FAILED:
            status = SourceFreshnessStatus.CHECK_FAILED
        else:
            instant = _utc(now or datetime.now(timezone.utc), "now")
            age = max(0, int((instant - latest_success.retrieved_at).total_seconds()))
            status = (
                SourceFreshnessStatus.FRESH
                if age <= source.freshness_ttl_seconds
                else SourceFreshnessStatus.STALE
            )
        age_seconds = None
        if latest_success is not None:
            instant = _utc(now or datetime.now(timezone.utc), "now")
            age_seconds = max(0, int((instant - latest_success.retrieved_at).total_seconds()))
        return ModelResearchFreshness(
            source_id=source_id, status=status, latest_attempt=latest_attempt,
            latest_success=latest_success, age_seconds=age_seconds,
            freshness_ttl_seconds=source.freshness_ttl_seconds,
        )
