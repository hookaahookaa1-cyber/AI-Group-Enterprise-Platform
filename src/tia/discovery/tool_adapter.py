"""Governed local SQLite adapter for creating Business-scoped discovery candidates.

This is a development/reference adapter only. Its destination fence is valid only
when the task store, invocation ledger, request repository and candidate repository
share one SQLite connection. It performs no network or provider calls.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from urllib.parse import urlsplit
from collections.abc import Mapping
from uuid import uuid4

from group_foundation.models import Scope
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.tool_broker import (
    ToolCallResult,
    ToolEffect,
    ToolLeaseFenceRejected,
    ToolSpec,
)
from tia.companies.models import CounterpartyRole
from tia.requests.models import TradeRequestStatus
from tia.requests.sqlite_repository import SQLiteTradeRequestRepository

from .models import CandidateSeed, DiscoveryCandidate
from .sqlite_repository import SQLiteDiscoveryRepository


DISCOVERY_CANDIDATE_TOOL_ID = "tia.discovery.candidate.create"
DISCOVERY_CANDIDATE_INPUT_CONTRACT = "TIA.DiscoveryCandidateSeed.v1"
DISCOVERY_CANDIDATE_OUTPUT_CONTRACT = "TIA.DiscoveryCandidate.v1"


def _validate_http_reference(value: str, field: str) -> None:
    if value != value.strip() or any(character.isspace() for character in value):
        raise ValueError(f"{field} must be a valid HTTP(S) URL without whitespace")
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid HTTP(S) URL") from exc
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError(f"{field} must be an HTTP(S) URL with a host and no embedded credentials")


def discovery_candidate_tool_spec() -> ToolSpec:
    """Return the immutable contract for the local candidate-create operation."""
    return ToolSpec(
        tool_id=DISCOVERY_CANDIDATE_TOOL_ID,
        capability="candidate.create",
        input_contract=DISCOVERY_CANDIDATE_INPUT_CONTRACT,
        output_contract=DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
        effect=ToolEffect.INTERNAL_WRITE,
    )


class SQLiteDiscoveryCandidateToolAdapter:
    """Atomically fence and persist one sourced candidate in the shared SQLite DB.

    ToolInvocationLedger remains the sole invocation/effect record. The candidate
    repository's natural key provides entity-level duplicate suppression; no second
    effect journal is introduced. A crash after the candidate commit but before the
    broker marks the invocation completed leaves an ambiguous started invocation,
    which must be reconciled and must not be blindly replayed.
    """

    supports_atomic_idempotency = True
    supports_monotonic_fencing = True

    def __init__(
        self,
        connection: sqlite3.Connection,
        *,
        task_store: SQLiteAgentTaskStore,
        invocation_ledger: SQLiteTIAToolInvocationLedger,
        request_repository: SQLiteTradeRequestRepository,
        candidate_repository: SQLiteDiscoveryRepository,
    ) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        shared = (
            getattr(task_store, "db", None),
            getattr(invocation_ledger, "connection", None),
            getattr(request_repository, "_connection", None),
            getattr(candidate_repository, "_connection", None),
        )
        if any(item is not connection for item in shared):
            raise ValueError("All governed discovery repositories and ledgers must share the exact SQLite connection")
        self._connection = connection
        self._task_store = task_store
        self._invocation_ledger = invocation_ledger
        self._request_repository = request_repository
        self._candidate_repository = candidate_repository

    async def invoke(
        self,
        payload: Mapping[str, object],
        *,
        scope: Scope,
        correlation_id: str,
        idempotency_key: str,
        actor_id: str,
        task_id: str,
    ) -> ToolCallResult:
        raise ToolLeaseFenceRejected(
            "Discovery candidate writes require a policy-bound worker, attempt and destination fence"
        )

    async def invoke_fenced(
        self,
        payload: Mapping[str, object],
        *,
        scope: Scope,
        correlation_id: str,
        idempotency_key: str,
        actor_id: str,
        task_id: str,
        worker_id: str,
        attempt_id: str,
        fencing_generation: int,
    ) -> ToolCallResult:
        if not isinstance(scope, Scope) or not scope.business_id:
            raise ToolLeaseFenceRejected("An exact Business scope is required")
        if any(not isinstance(value, str) or not value.strip() for value in (
            correlation_id, idempotency_key, actor_id, task_id, worker_id, attempt_id,
        )):
            raise ToolLeaseFenceRejected("Invocation identity is incomplete")
        if isinstance(fencing_generation, bool) or not isinstance(fencing_generation, int) or fencing_generation < 1:
            raise ToolLeaseFenceRejected("A positive fencing generation is required")
        if not isinstance(payload, Mapping):
            raise ValueError("payload must be a mapping")

        required = {
            "request_id", "legal_name", "country", "roles",
            "source_url", "source_name", "discovered_at",
        }
        allowed = required | {"website_url"}
        if set(payload) - allowed or not required.issubset(payload):
            raise ValueError("payload does not match TIA.DiscoveryCandidateSeed.v1")
        safe_payload = dict(payload)
        canonical = json.dumps(
            safe_payload, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )
        payload_digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        request_id = safe_payload["request_id"]
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")

        for field in (
            "legal_name", "country", "source_url", "source_name", "discovered_at",
        ):
            value = safe_payload[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        website_url = safe_payload.get("website_url")
        if website_url is not None and (
            not isinstance(website_url, str) or not website_url.strip()
        ):
            raise ValueError("website_url must be null or a non-empty string")
        _validate_http_reference(safe_payload["source_url"], "source_url")
        if website_url is not None:
            _validate_http_reference(website_url, "website_url")
        try:
            discovered_at = datetime.fromisoformat(
                safe_payload["discovered_at"].replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValueError("discovered_at must be an ISO-8601 timestamp") from exc
        if discovered_at.tzinfo is None or discovered_at.utcoffset() is None:
            raise ValueError("discovered_at must include an explicit UTC offset")

        roles_raw = safe_payload["roles"]
        if (
            not isinstance(roles_raw, (list, tuple))
            or not roles_raw
            or any(not isinstance(item, str) or not item.strip() for item in roles_raw)
        ):
            raise ValueError("roles must be a non-empty list of non-empty role strings")
        try:
            roles = tuple(CounterpartyRole(item) for item in roles_raw)
        except ValueError as exc:
            raise ValueError("roles contains an unsupported counterparty role") from exc

        seed = CandidateSeed(
            legal_name=safe_payload["legal_name"],
            country=safe_payload["country"],
            roles=roles,
            source_url=safe_payload["source_url"],
            source_name=safe_payload["source_name"],
            discovered_at=safe_payload["discovered_at"],
            website_url=website_url,
        )

        tool_ref = (
            f"{DISCOVERY_CANDIDATE_TOOL_ID}|{DISCOVERY_CANDIDATE_INPUT_CONTRACT}|"
            f"{DISCOVERY_CANDIDATE_OUTPUT_CONTRACT}"
        )
        if self._connection.in_transaction:
            raise ToolLeaseFenceRejected("Destination fence cannot join an unrelated active transaction")

        try:
            self._connection.execute("BEGIN IMMEDIATE")

            # The authoritative task row, invocation claim and destination write
            # are checked/committed under this same SQLite write lock.
            if not self._task_store.is_attempt_current(
                task_id, worker_id, attempt_id, fencing_generation,
            ):
                raise ToolLeaseFenceRejected("Destination rejected a stale worker/attempt lease")

            task_row = self._connection.execute(
                """SELECT task_json,state,selected_worker_id,last_attempt_id,
                          fencing_generation,business_id
                   FROM tia_agent_tasks WHERE task_id=?""",
                (task_id,),
            ).fetchone()
            if task_row is None:
                raise ToolLeaseFenceRejected("Destination task identity does not exist")
            task_data = json.loads(task_row["task_json"])
            task_scope = task_data["scope"]
            stored_scope = Scope(
                task_scope["group_id"],
                company_id=task_scope.get("company_id"),
                business_id=task_scope.get("business_id"),
            )
            policy = task_data.get("execution_policy")
            if (
                stored_scope != scope
                or task_row["business_id"] != scope.business_id
                or task_row["state"] != "IN_PROGRESS"
                or task_row["selected_worker_id"] != worker_id
                or task_row["last_attempt_id"] != attempt_id
                or task_row["fencing_generation"] != fencing_generation
                or task_data.get("correlation_id") != correlation_id
                or task_data.get("request_id") != request_id
                # ToolBroker supplies the declared TIA role ID as actor_id.
                # This binds metadata to the immutable task role; it is not
                # a substitute for Foundation authentication at broker entry.
                or task_data.get("role_id") != actor_id
                or not isinstance(policy, dict)
                or not isinstance(policy.get("allowed_alternate_worker_ids"), list)
                or worker_id not in (
                    policy.get("primary_worker_id"),
                    *policy.get("allowed_alternate_worker_ids", []),
                )
                or policy.get("effect_class") not in {"idempotent_write", "external_non_idempotent"}
            ):
                raise ToolLeaseFenceRejected("Destination task, worker, attempt or scope binding does not match")

            invocation = self._connection.execute(
                """SELECT group_id,company_id,business_id,payload_digest,status
                   FROM tia_tool_invocations
                   WHERE task_id=? AND tool_ref=? AND idempotency_key=?""",
                (task_id, tool_ref, idempotency_key),
            ).fetchone()
            if invocation is None:
                raise ToolLeaseFenceRejected("The ToolInvocationLedger claim is missing")
            invocation_scope = Scope(
                invocation["group_id"],
                company_id=invocation["company_id"],
                business_id=invocation["business_id"],
            )
            if (
                invocation_scope != scope
                or invocation["payload_digest"] != payload_digest
                or invocation["status"] != "started"
            ):
                raise ToolLeaseFenceRejected("The invocation claim is stale or bound to another payload")

            request = self._request_repository.get_for_business(
                request_id, business_id=scope.business_id,
            )
            if request.scope != scope or request.status != TradeRequestStatus.IN_DISCOVERY:
                raise ToolLeaseFenceRejected("Trade request is outside scope or not in discovery")

            candidate = DiscoveryCandidate.from_seed(
                candidate_id=uuid4().hex, request=request, seed=seed,
            )
            created = self._candidate_repository.add(candidate)
            self._connection.commit()
        except Exception:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise

        return ToolCallResult(
            tool_id=DISCOVERY_CANDIDATE_TOOL_ID,
            output_contract=DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
            payload={
                "request_id": request_id,
                "candidate_id": candidate.candidate_id if created else None,
                "created": created,
                "duplicate": not created,
            },
            warnings=() if created else ("A candidate with the same Business/request/name/country already exists",),
        )
