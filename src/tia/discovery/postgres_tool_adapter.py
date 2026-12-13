"""Governed PostgreSQL destination adapter for Business-scoped Discovery candidates.

This adapter is explicitly injected and performs no network/provider calls.
Task lease, invocation claim, request lifecycle and candidate insert are
revalidated/locked in one caller-owned PostgreSQL transaction.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime
from uuid import uuid4

from group_foundation.models import Scope
from tia.agents.tool_broker import (
    ToolCallResult, ToolEffect, ToolLeaseFenceRejected, ToolSpec,
)
from tia.companies.models import CounterpartyRole
from tia.requests.models import TradeRequestStatus

from .models import CandidateSeed, DiscoveryCandidate
from .tool_adapter import (
    DISCOVERY_CANDIDATE_INPUT_CONTRACT,
    DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
    DISCOVERY_CANDIDATE_TOOL_ID,
    _validate_http_reference,
    discovery_candidate_tool_spec,
)


class PostgreSQLDiscoveryCandidateToolAdapter:
    """Atomic destination fence over one exact PostgreSQL connection.

    ToolInvocationLedger remains the sole invocation/effect record. The
    Discovery repository's natural key provides entity-level duplicate
    suppression. If commit acknowledgement is lost, the caller must preserve
    the started invocation as UNKNOWN/reconciliation-required and must not
    blindly replay the candidate write.
    """

    supports_atomic_idempotency = True
    supports_monotonic_fencing = True

    def __init__(
        self,
        connection,
        *,
        task_store,
        invocation_ledger,
        request_repository,
        candidate_repository,
    ) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(
            getattr(connection, "transaction", None)
        ):
            raise TypeError("A caller-managed psycopg connection is required")
        shared = (
            getattr(task_store, "connection", None),
            getattr(invocation_ledger, "connection", None),
            getattr(request_repository, "connection", None),
            getattr(candidate_repository, "connection", None),
        )
        if any(item is not connection for item in shared):
            raise ValueError(
                "All governed PostgreSQL discovery repositories and ledgers must share the exact connection"
            )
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

        transaction_status = getattr(
            getattr(self._connection, "info", None), "transaction_status", None,
        )
        if transaction_status is not None and transaction_status != 0:
            raise ToolLeaseFenceRejected(
                "Destination fence cannot join an unrelated active transaction"
            )

        with self._connection.transaction():
            with self._connection.cursor() as cur:
                # Lock the authoritative task row first. Subsequent validation
                # and destination writes remain in this same transaction.
                cur.execute(
                    """SELECT task_json,state,selected_worker_id,last_attempt_id,
                              fencing_generation,business_id
                       FROM tia_agent_tasks WHERE task_id=%s FOR UPDATE""",
                    (task_id,),
                )
                task_row = cur.fetchone()
            if task_row is None:
                raise ToolLeaseFenceRejected("Destination task identity does not exist")

            task_raw = task_row[0]
            task_data = task_raw if isinstance(task_raw, dict) else json.loads(task_raw)
            task_scope = task_data["scope"]
            stored_scope = Scope(
                task_scope["group_id"],
                company_id=task_scope.get("company_id"),
                business_id=task_scope.get("business_id"),
            )
            policy = task_data.get("execution_policy")
            if (
                stored_scope != scope
                or task_row[5] != scope.business_id
                or task_row[1] != "IN_PROGRESS"
                or task_row[2] != worker_id
                or task_row[3] != attempt_id
                or task_row[4] != fencing_generation
                or task_data.get("correlation_id") != correlation_id
                or task_data.get("request_id") != request_id
                # ToolBroker supplies the declared TIA role ID as actor_id.
                # This binds metadata to the immutable task role; it is not a
                # substitute for Foundation authentication at broker entry.
                or task_data.get("role_id") != actor_id
                or not isinstance(policy, dict)
                or not isinstance(policy.get("allowed_alternate_worker_ids"), list)
                or worker_id not in (
                    policy.get("primary_worker_id"),
                    *policy.get("allowed_alternate_worker_ids", []),
                )
                or policy.get("effect_class") not in {"idempotent_write", "external_non_idempotent"}
            ):
                raise ToolLeaseFenceRejected(
                    "Destination task, worker, attempt or scope binding does not match"
                )
            if not self._task_store.is_attempt_current(
                task_id, worker_id, attempt_id, fencing_generation,
            ):
                raise ToolLeaseFenceRejected("Destination rejected a stale worker/attempt lease")

            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT group_id,company_id,business_id,payload_digest,status
                       FROM tia_tool_invocations
                       WHERE task_id=%s AND tool_ref=%s AND idempotency_key=%s
                       FOR UPDATE""",
                    (task_id, tool_ref, idempotency_key),
                )
                invocation = cur.fetchone()
            if invocation is None:
                raise ToolLeaseFenceRejected("The ToolInvocationLedger claim is missing")
            invocation_scope = Scope(
                invocation[0], company_id=invocation[1], business_id=invocation[2],
            )
            if (
                invocation_scope != scope
                or invocation[3] != payload_digest
                or invocation[4] != "started"
            ):
                raise ToolLeaseFenceRejected(
                    "The invocation claim is stale or bound to another payload"
                )

            request = self._request_repository.get_for_business_for_update(
                request_id, business_id=scope.business_id,
            )
            if request.scope != scope or request.status != TradeRequestStatus.IN_DISCOVERY:
                raise ToolLeaseFenceRejected(
                    "Trade request is outside scope or not in discovery"
                )

            candidate = DiscoveryCandidate.from_seed(
                candidate_id=uuid4().hex, request=request, seed=seed,
            )
            created = self._candidate_repository.add(candidate)

        return ToolCallResult(
            tool_id=DISCOVERY_CANDIDATE_TOOL_ID,
            output_contract=DISCOVERY_CANDIDATE_OUTPUT_CONTRACT,
            payload={
                "request_id": request_id,
                "candidate_id": candidate.candidate_id if created else None,
                "created": created,
                "duplicate": not created,
            },
            warnings=() if created else (
                "A candidate with the same Business/request/name/country already exists",
            ),
        )


__all__ = ["PostgreSQLDiscoveryCandidateToolAdapter"]
