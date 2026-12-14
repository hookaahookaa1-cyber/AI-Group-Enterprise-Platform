"""Versioned SQLite persistence for AI model targets and workload routes.

This is a reference persistence adapter. Authentication, authorization and
provider activation remain outside the repository and must be enforced by
application services before writes or live model execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3
from typing import Sequence

from tia.agents.model_routing import (
    ConfiguredModelRouter, DataClassification, ModelRoute, ModelTarget, ModelTier,
)


class ModelConfigurationError(RuntimeError):
    pass


class ModelConfigurationConflict(ModelConfigurationError):
    pass


class ModelConfigurationNotFound(ModelConfigurationError):
    pass


@dataclass(frozen=True, slots=True)
class ModelConfigurationSnapshot:
    scope_id: str
    version: int
    targets: tuple[ModelTarget, ...]
    routes: tuple[ModelRoute, ...]
    created_at: datetime
    created_by: str
    change_reason: str
    action: str


class SQLiteModelConfigurationStore:
    """Append-only configuration versions with optimistic concurrency and audit."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        if connection.in_transaction:
            raise RuntimeError("configuration store initialization requires an idle connection")
        self.db = connection
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_config_versions (
                scope_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                created_by TEXT NOT NULL,
                change_reason TEXT NOT NULL,
                action TEXT NOT NULL,
                PRIMARY KEY(scope_id, version)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_config_heads (
                scope_id TEXT PRIMARY KEY,
                current_version INTEGER NOT NULL
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS ai_model_config_audit (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                actor_id TEXT NOT NULL,
                action TEXT NOT NULL,
                change_reason TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            )
        """)
        self.db.commit()

    @staticmethod
    def _validate_text(value: str, name: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 200:
            raise ValueError(f"{name} must be non-empty text <=200 characters")
        return value.strip()

    @staticmethod
    def _encode(targets: Sequence[ModelTarget], routes: Sequence[ModelRoute]) -> str:
        ConfiguredModelRouter(targets=targets, routes=routes)
        payload = {
            "targets": [{
                "target_id": item.target_id,
                "provider_id": item.provider_id,
                "model_id": item.model_id,
                "tier": item.tier.value,
                "allowed_classifications": [value.value for value in item.allowed_classifications],
                "enabled": item.enabled,
                "provider_account_id": item.provider_account_id,
                "provider_project_id": item.provider_project_id,
                "quota_scope_id": item.quota_scope_id,
                "api_surface": item.api_surface,
                "secret_reference_id": item.secret_reference_id,
            } for item in targets],
            "routes": [{
                "workload_id": item.workload_id,
                "primary_target_id": item.primary_target_id,
                "fallback_target_ids": list(item.fallback_target_ids),
            } for item in routes],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def _decode(row: sqlite3.Row) -> ModelConfigurationSnapshot:
        payload = json.loads(row["config_json"])
        targets = tuple(ModelTarget(
            target_id=item["target_id"], provider_id=item["provider_id"],
            model_id=item["model_id"], tier=ModelTier(item["tier"]),
            allowed_classifications=tuple(DataClassification(value) for value in item["allowed_classifications"]),
            enabled=item["enabled"],
            provider_account_id=item.get("provider_account_id"),
            provider_project_id=item.get("provider_project_id"),
            quota_scope_id=item.get("quota_scope_id"),
            api_surface=item.get("api_surface"),
            secret_reference_id=item.get("secret_reference_id"),
        ) for item in payload["targets"])
        routes = tuple(ModelRoute(
            workload_id=item["workload_id"], primary_target_id=item["primary_target_id"],
            fallback_target_ids=tuple(item["fallback_target_ids"]),
        ) for item in payload["routes"])
        ConfiguredModelRouter(targets=targets, routes=routes)
        return ModelConfigurationSnapshot(
            scope_id=row["scope_id"], version=row["version"], targets=targets,
            routes=routes, created_at=datetime.fromisoformat(row["created_at"]),
            created_by=row["created_by"], change_reason=row["change_reason"],
            action=row["action"],
        )

    def current_version(self, scope_id: str) -> int:
        scope = self._validate_text(scope_id, "scope_id")
        row = self.db.execute(
            "SELECT current_version FROM ai_model_config_heads WHERE scope_id=?", (scope,)
        ).fetchone()
        return int(row["current_version"]) if row else 0

    def save(
        self, *, scope_id: str, targets: Sequence[ModelTarget],
        routes: Sequence[ModelRoute], actor_id: str, change_reason: str,
        expected_version: int,
    ) -> ModelConfigurationSnapshot:
        scope = self._validate_text(scope_id, "scope_id")
        actor = self._validate_text(actor_id, "actor_id")
        reason = self._validate_text(change_reason, "change_reason")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 0:
            raise ValueError("expected_version must be a non-negative integer")
        encoded = self._encode(tuple(targets), tuple(routes))
        if self.db.in_transaction:
            raise RuntimeError("configuration save cannot start inside an active transaction")
        now = datetime.now(timezone.utc)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT current_version FROM ai_model_config_heads WHERE scope_id=?", (scope,)
            ).fetchone()
            current = int(row["current_version"]) if row else 0
            if current != expected_version:
                raise ModelConfigurationConflict(
                    f"configuration version changed; expected {expected_version}, current {current}"
                )
            version = current + 1
            self.db.execute(
                "INSERT INTO ai_model_config_versions VALUES (?,?,?,?,?,?,?)",
                (scope, version, encoded, now.isoformat(), actor, reason, "save"),
            )
            self.db.execute(
                "INSERT INTO ai_model_config_heads(scope_id,current_version) VALUES(?,?) "
                "ON CONFLICT(scope_id) DO UPDATE SET current_version=excluded.current_version",
                (scope, version),
            )
            self.db.execute(
                "INSERT INTO ai_model_config_audit(scope_id,version,actor_id,action,change_reason,occurred_at) "
                "VALUES(?,?,?,?,?,?)",
                (scope, version, actor, "save", reason, now.isoformat()),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return self.get_version(scope, version)

    def get_version(self, scope_id: str, version: int) -> ModelConfigurationSnapshot:
        scope = self._validate_text(scope_id, "scope_id")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")
        row = self.db.execute(
            "SELECT * FROM ai_model_config_versions WHERE scope_id=? AND version=?",
            (scope, version),
        ).fetchone()
        if row is None:
            raise ModelConfigurationNotFound(f"{scope}@{version}")
        return self._decode(row)

    def get_current(self, scope_id: str) -> ModelConfigurationSnapshot:
        scope = self._validate_text(scope_id, "scope_id")
        version = self.current_version(scope)
        if version == 0:
            raise ModelConfigurationNotFound(scope)
        return self.get_version(scope, version)

    def rollback(
        self, *, scope_id: str, to_version: int, actor_id: str,
        change_reason: str, expected_version: int,
    ) -> ModelConfigurationSnapshot:
        prior = self.get_version(scope_id, to_version)
        scope = self._validate_text(scope_id, "scope_id")
        actor = self._validate_text(actor_id, "actor_id")
        reason = self._validate_text(change_reason, "change_reason")
        if self.db.in_transaction:
            raise RuntimeError("configuration rollback cannot start inside an active transaction")
        now = datetime.now(timezone.utc)
        encoded = self._encode(prior.targets, prior.routes)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT current_version FROM ai_model_config_heads WHERE scope_id=?", (scope,)
            ).fetchone()
            current = int(row["current_version"]) if row else 0
            if current != expected_version:
                raise ModelConfigurationConflict(
                    f"configuration version changed; expected {expected_version}, current {current}"
                )
            version = current + 1
            self.db.execute(
                "INSERT INTO ai_model_config_versions VALUES (?,?,?,?,?,?,?)",
                (scope, version, encoded, now.isoformat(), actor, reason, f"rollback:{to_version}"),
            )
            self.db.execute(
                "UPDATE ai_model_config_heads SET current_version=? WHERE scope_id=?",
                (version, scope),
            )
            self.db.execute(
                "INSERT INTO ai_model_config_audit(scope_id,version,actor_id,action,change_reason,occurred_at) "
                "VALUES(?,?,?,?,?,?)",
                (scope, version, actor, f"rollback:{to_version}", reason, now.isoformat()),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return self.get_version(scope, version)

    def list_audit(self, scope_id: str, *, limit: int = 100) -> tuple[dict[str, object], ...]:
        scope = self._validate_text(scope_id, "scope_id")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self.db.execute(
            "SELECT version,actor_id,action,change_reason,occurred_at "
            "FROM ai_model_config_audit WHERE scope_id=? ORDER BY audit_id DESC LIMIT ?",
            (scope, limit),
        ).fetchall()
        return tuple(dict(row) for row in rows)
