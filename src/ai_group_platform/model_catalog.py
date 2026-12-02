"""Evidence-backed model candidate catalogue with append-only revisions.

Catalogue approval is informational governance only: it never enables a provider,
creates credentials, selects a route, or authorizes paid usage.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import sqlite3
from typing import Sequence
from urllib.parse import urlparse


class ModelCatalogError(RuntimeError):
    pass


class ModelCatalogConflict(ModelCatalogError):
    pass


class ModelCatalogNotFound(ModelCatalogError):
    pass


@dataclass(frozen=True, slots=True)
class ModelSource:
    url: str
    label: str
    checked_at: datetime

    def __post_init__(self) -> None:
        parsed = urlparse(self.url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("model source URL must be an absolute HTTPS URL")
        if not self.label.strip() or len(self.label) > 200:
            raise ValueError("source label is required and must be <=200 characters")
        if self.checked_at.tzinfo is None:
            raise ValueError("source checked_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class ModelCandidate:
    candidate_id: str
    provider_id: str
    model_id: str
    tier: str
    status: str = "candidate"
    context_window_tokens: int | None = None
    input_price_per_million: Decimal | None = None
    output_price_per_million: Decimal | None = None
    capabilities: tuple[str, ...] = ()
    rate_limit_notes: str | None = None
    privacy_notes: str | None = None
    region_notes: str | None = None
    strengths: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    sources: tuple[ModelSource, ...] = ()
    last_verified_at: datetime | None = None

    def __post_init__(self) -> None:
        for name in ("candidate_id", "provider_id", "model_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 160:
                raise ValueError(f"{name} must be non-empty text <=160 characters")
        if self.tier not in {"local", "free", "paid", "unknown"}:
            raise ValueError("tier must be local, free, paid, or unknown")
        if self.status not in {"candidate", "approved", "retired"}:
            raise ValueError("status must be candidate, approved, or retired")
        if self.context_window_tokens is not None and (
            isinstance(self.context_window_tokens, bool)
            or not isinstance(self.context_window_tokens, int)
            or self.context_window_tokens <= 0
        ):
            raise ValueError("context_window_tokens must be a positive integer or unknown")
        for name in ("input_price_per_million", "output_price_per_million"):
            value = getattr(self, name)
            if value is not None:
                if isinstance(value, bool):
                    raise ValueError(f"{name} must be non-negative or unknown")
                try:
                    parsed = value if isinstance(value, Decimal) else Decimal(str(value))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise ValueError(f"{name} must be a valid decimal") from exc
                if not parsed.is_finite() or parsed < 0:
                    raise ValueError(f"{name} must be finite and non-negative")
                object.__setattr__(self, name, parsed)
        for name in ("capabilities", "strengths", "limitations"):
            values = tuple(getattr(self, name))
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{name} must contain non-empty strings")
            object.__setattr__(self, name, values)
        object.__setattr__(self, "sources", tuple(self.sources))
        if any(not isinstance(source, ModelSource) for source in self.sources):
            raise ValueError("sources must contain ModelSource records")
        if self.last_verified_at is not None and self.last_verified_at.tzinfo is None:
            raise ValueError("last_verified_at must be timezone-aware")


@dataclass(frozen=True, slots=True)
class ModelCandidateSnapshot:
    candidate: ModelCandidate
    version: int
    recorded_at: datetime
    recorded_by: str
    change_reason: str


def _decimal_text(value: Decimal | None) -> str | None:
    return str(value) if value is not None else None


def _encode(candidate: ModelCandidate) -> str:
    payload = {
        "candidate_id": candidate.candidate_id,
        "provider_id": candidate.provider_id,
        "model_id": candidate.model_id,
        "tier": candidate.tier,
        "status": candidate.status,
        "context_window_tokens": candidate.context_window_tokens,
        "input_price_per_million": _decimal_text(candidate.input_price_per_million),
        "output_price_per_million": _decimal_text(candidate.output_price_per_million),
        "capabilities": list(candidate.capabilities),
        "rate_limit_notes": candidate.rate_limit_notes,
        "privacy_notes": candidate.privacy_notes,
        "region_notes": candidate.region_notes,
        "strengths": list(candidate.strengths),
        "limitations": list(candidate.limitations),
        "sources": [{
            "url": item.url, "label": item.label,
            "checked_at": item.checked_at.isoformat(),
        } for item in candidate.sources],
        "last_verified_at": candidate.last_verified_at.isoformat() if candidate.last_verified_at else None,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _decode(payload: str) -> ModelCandidate:
    item = json.loads(payload)
    return ModelCandidate(
        candidate_id=item["candidate_id"], provider_id=item["provider_id"],
        model_id=item["model_id"], tier=item["tier"], status=item["status"],
        context_window_tokens=item["context_window_tokens"],
        input_price_per_million=Decimal(item["input_price_per_million"]) if item["input_price_per_million"] is not None else None,
        output_price_per_million=Decimal(item["output_price_per_million"]) if item["output_price_per_million"] is not None else None,
        capabilities=tuple(item["capabilities"]), rate_limit_notes=item["rate_limit_notes"],
        privacy_notes=item["privacy_notes"], region_notes=item["region_notes"],
        strengths=tuple(item["strengths"]), limitations=tuple(item["limitations"]),
        sources=tuple(ModelSource(source["url"], source["label"], datetime.fromisoformat(source["checked_at"])) for source in item["sources"]),
        last_verified_at=datetime.fromisoformat(item["last_verified_at"]) if item["last_verified_at"] else None,
    )


class SQLiteModelCandidateCatalog:
    """Append-only candidate history with per-candidate optimistic concurrency."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("a caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("model candidate catalog initialization requires an idle connection")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_candidate_versions (
                candidate_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                candidate_json TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                recorded_by TEXT NOT NULL,
                change_reason TEXT NOT NULL,
                PRIMARY KEY(candidate_id, version)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_candidate_heads (
                candidate_id TEXT PRIMARY KEY,
                current_version INTEGER NOT NULL
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_candidate_audit (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                actor_id TEXT NOT NULL,
                change_reason TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            )
        """)
        self.db.commit()

    @staticmethod
    def _text(value: str, name: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise ValueError(f"{name} must be non-empty text <=200 characters")
        return value.strip()

    def current_version(self, candidate_id: str) -> int:
        key = self._text(candidate_id, "candidate_id")
        row = self.db.execute(
            "SELECT current_version FROM ai_model_candidate_heads WHERE candidate_id=?", (key,)
        ).fetchone()
        return int(row["current_version"]) if row else 0

    def save(
        self, candidate: ModelCandidate, *, actor_id: str,
        change_reason: str, expected_version: int,
    ) -> ModelCandidateSnapshot:
        if not isinstance(candidate, ModelCandidate):
            raise TypeError("candidate must be a ModelCandidate")
        actor = self._text(actor_id, "actor_id")
        reason = self._text(change_reason, "change_reason")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        encoded = _encode(candidate)
        if self.db.in_transaction:
            raise RuntimeError("catalog save cannot start inside an active transaction")
        now = datetime.now(timezone.utc)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            current = self.current_version(candidate.candidate_id)
            if current != expected_version:
                raise ModelCatalogConflict(
                    f"candidate version changed; expected {expected_version}, current {current}"
                )
            version = current + 1
            self.db.execute(
                "INSERT INTO ai_model_candidate_versions VALUES (?,?,?,?,?,?)",
                (candidate.candidate_id, version, encoded, now.isoformat(), actor, reason),
            )
            self.db.execute(
                "INSERT INTO ai_model_candidate_heads VALUES (?,?) "
                "ON CONFLICT(candidate_id) DO UPDATE SET current_version=excluded.current_version",
                (candidate.candidate_id, version),
            )
            self.db.execute(
                "INSERT INTO ai_model_candidate_audit(candidate_id,version,actor_id,change_reason,occurred_at) "
                "VALUES(?,?,?,?,?)",
                (candidate.candidate_id, version, actor, reason, now.isoformat()),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return self.get_version(candidate.candidate_id, version)

    def get_version(self, candidate_id: str, version: int) -> ModelCandidateSnapshot:
        key = self._text(candidate_id, "candidate_id")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")
        row = self.db.execute(
            "SELECT * FROM ai_model_candidate_versions WHERE candidate_id=? AND version=?",
            (key, version),
        ).fetchone()
        if row is None:
            raise ModelCatalogNotFound(f"{key}@{version}")
        return ModelCandidateSnapshot(
            candidate=_decode(row["candidate_json"]), version=row["version"],
            recorded_at=datetime.fromisoformat(row["recorded_at"]),
            recorded_by=row["recorded_by"], change_reason=row["change_reason"],
        )

    def get_current(self, candidate_id: str) -> ModelCandidateSnapshot:
        version = self.current_version(candidate_id)
        if version == 0:
            raise ModelCatalogNotFound(candidate_id)
        return self.get_version(candidate_id, version)

    def list_current(self, *, status: str | None = None, limit: int = 100) -> tuple[ModelCandidateSnapshot, ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if status is not None and status not in {"candidate", "approved", "retired"}:
            raise ValueError("invalid candidate status")
        rows = self.db.execute(
            "SELECT v.* FROM ai_model_candidate_versions v "
            "JOIN ai_model_candidate_heads h ON h.candidate_id=v.candidate_id AND h.current_version=v.version "
            "ORDER BY v.candidate_id LIMIT ?", (limit,)
        ).fetchall()
        snapshots = tuple(self.get_version(row["candidate_id"], row["version"]) for row in rows)
        return tuple(item for item in snapshots if status is None or item.candidate.status == status)

    def list_audit(self, candidate_id: str, *, limit: int = 100) -> tuple[dict[str, object], ...]:
        key = self._text(candidate_id, "candidate_id")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.db.execute(
            "SELECT version,actor_id,change_reason,occurred_at FROM ai_model_candidate_audit "
            "WHERE candidate_id=? ORDER BY audit_id DESC LIMIT ?", (key, limit)
        ).fetchall()
        return tuple(dict(row) for row in rows)
