"""Provider-neutral quota and spend guard for external service usage.

This module is a local reference control. It does not connect to providers,
estimate prices, authorize payments, or activate paid services.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import StrEnum
import sqlite3
from typing import Callable, Mapping


class UsageControlError(RuntimeError):
    pass


class UsagePolicyNotFound(UsageControlError):
    pass


class UsagePolicyConflict(UsageControlError):
    pass


class UsageIdempotencyConflict(UsageControlError):
    pass


class PaidUsageNotApproved(UsageControlError):
    pass


class UsageQuotaExceeded(UsageControlError):
    pass


class UsageBudgetExceeded(UsageControlError):
    pass


class UsageReservationNotFound(UsageControlError):
    pass


class UsageReservationAlreadyExists(UsageControlError):
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(f"idempotent reservation already exists; provider execution must not be replayed: {reservation_id}")


class UsageSettlementExceeded(UsageControlError):
    def __init__(self, reservation_id: str) -> None:
        self.reservation_id = reservation_id
        super().__init__(f"actual provider usage exceeded its reservation and requires reconciliation: {reservation_id}")


class UsageReservationStatus(StrEnum):
    RESERVED = "RESERVED"
    SETTLED = "SETTLED"
    RELEASED = "RELEASED"
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")
    return value.astimezone(timezone.utc)


def _decimal(value: Decimal, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a Decimal")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a valid Decimal") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


@dataclass(frozen=True, slots=True)
class ProviderUsagePolicy:
    policy_id: str
    business_id: str
    provider_id: str
    service_id: str
    window_start: datetime
    window_end: datetime
    unit_limit: int
    spend_limit: Decimal
    currency: str = "USD"
    paid_usage_approved: bool = False
    approval_reference: str | None = None
    active: bool = True

    def __post_init__(self) -> None:
        for name in ("policy_id", "business_id", "provider_id", "service_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise ValueError(f"{name} must be non-empty text <=128 characters")
        start = _aware(self.window_start, "window_start")
        end = _aware(self.window_end, "window_end")
        if start >= end:
            raise ValueError("policy window_start must be earlier than window_end")
        if isinstance(self.unit_limit, bool) or not isinstance(self.unit_limit, int) or self.unit_limit < 1:
            raise ValueError("unit_limit must be a positive integer")
        _decimal(self.spend_limit, "spend_limit")
        if not isinstance(self.currency, str) or len(self.currency) != 3 or not self.currency.isalpha() or self.currency.upper() != self.currency:
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.paid_usage_approved, bool) or not isinstance(self.active, bool):
            raise ValueError("approval and active flags must be boolean")
        if self.paid_usage_approved and (
            not isinstance(self.approval_reference, str) or not self.approval_reference.strip()
        ):
            raise ValueError("paid usage requires an explicit approval reference")
        if not self.paid_usage_approved and self.approval_reference is not None:
            raise ValueError("approval_reference is only valid for approved paid usage")
        object.__setattr__(self, "window_start", start)
        object.__setattr__(self, "window_end", end)
        object.__setattr__(self, "spend_limit", _decimal(self.spend_limit, "spend_limit"))


@dataclass(frozen=True, slots=True)
class UsageReservation:
    reservation_id: str
    policy_id: str
    business_id: str
    idempotency_key: str
    units: int
    reserved_cost: Decimal
    currency: str
    status: UsageReservationStatus
    created_at: datetime
    actual_units: int | None = None
    actual_cost: Decimal | None = None
    settled_at: datetime | None = None
    actual_cost_basis: str | None = None


@dataclass(frozen=True, slots=True)
class UsageSnapshot:
    policy_id: str
    business_id: str
    provider_id: str
    service_id: str
    window_start: datetime
    window_end: datetime
    unit_limit: int
    units_committed: int
    units_remaining: int
    spend_limit: Decimal
    spend_committed: Decimal
    spend_remaining: Decimal
    currency: str
    paid_usage_approved: bool
    approval_reference: str | None


class SQLiteProviderUsageGuard:
    """Atomic, business-scoped usage reservations with fail-closed paid usage."""

    def __init__(
        self, connection: sqlite3.Connection, *,
        approval_verifier: Callable[[ProviderUsagePolicy], bool] | None = None,
    ) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        verifier_repository = getattr(approval_verifier, "_repository", None)
        verifier_connection = getattr(verifier_repository, "connection", None)
        if verifier_connection is not None and verifier_connection is not connection:
            raise ValueError("Foundation approval verifier must use the exact usage connection")
        self._connection = connection
        self._approval_verifier = approval_verifier
        self._connection.row_factory = sqlite3.Row
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS provider_usage_policies (
                policy_id TEXT PRIMARY KEY,
                business_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                service_id TEXT NOT NULL,
                window_start TEXT NOT NULL,
                window_end TEXT NOT NULL,
                unit_limit INTEGER NOT NULL,
                spend_limit TEXT NOT NULL,
                currency TEXT NOT NULL,
                paid_usage_approved INTEGER NOT NULL,
                approval_reference TEXT,
                active INTEGER NOT NULL
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS provider_usage_reservations (
                reservation_id TEXT PRIMARY KEY,
                policy_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                units INTEGER NOT NULL,
                reserved_cost TEXT NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                actual_units INTEGER,
                actual_cost TEXT,
                settled_at TEXT,
                actual_cost_basis TEXT,
                UNIQUE(business_id, idempotency_key),
                FOREIGN KEY(policy_id) REFERENCES provider_usage_policies(policy_id)
            )
            """
        )
        self._connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_provider_usage_policy_status
            ON provider_usage_reservations(policy_id, status)
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS provider_usage_audit_outbox (
                event_id TEXT PRIMARY KEY,
                reservation_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL,
                provider_id TEXT NOT NULL,
                service_id TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                provider_request_id TEXT NOT NULL,
                provider_receipt_ref TEXT NOT NULL,
                actual_units INTEGER NOT NULL,
                actual_cost TEXT NOT NULL,
                cost_basis TEXT NOT NULL DEFAULT 'UNKNOWN',
                currency TEXT NOT NULL,
                outcome TEXT NOT NULL,
                created_at TEXT NOT NULL,
                delivered_at TEXT
            )
            """
        )
        reservation_columns = {row["name"] for row in self._connection.execute("PRAGMA table_info(provider_usage_reservations)")}
        if "actual_cost_basis" not in reservation_columns:
            self._connection.execute("ALTER TABLE provider_usage_reservations ADD COLUMN actual_cost_basis TEXT")
        outbox_columns = {row["name"] for row in self._connection.execute("PRAGMA table_info(provider_usage_audit_outbox)")}
        if "cost_basis" not in outbox_columns:
            self._connection.execute("ALTER TABLE provider_usage_audit_outbox ADD COLUMN cost_basis TEXT NOT NULL DEFAULT 'UNKNOWN'")

    @staticmethod
    def _policy(row: sqlite3.Row) -> ProviderUsagePolicy:
        return ProviderUsagePolicy(
            policy_id=row["policy_id"],
            business_id=row["business_id"],
            provider_id=row["provider_id"],
            service_id=row["service_id"],
            window_start=datetime.fromisoformat(row["window_start"]),
            window_end=datetime.fromisoformat(row["window_end"]),
            unit_limit=row["unit_limit"],
            spend_limit=Decimal(row["spend_limit"]),
            currency=row["currency"],
            paid_usage_approved=bool(row["paid_usage_approved"]),
            approval_reference=row["approval_reference"],
            active=bool(row["active"]),
        )

    @staticmethod
    def _reservation(row: sqlite3.Row) -> UsageReservation:
        return UsageReservation(
            reservation_id=row["reservation_id"],
            policy_id=row["policy_id"],
            business_id=row["business_id"],
            idempotency_key=row["idempotency_key"],
            units=row["units"],
            reserved_cost=Decimal(row["reserved_cost"]),
            currency=row["currency"],
            status=UsageReservationStatus(row["status"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            actual_units=row["actual_units"],
            actual_cost=Decimal(row["actual_cost"]) if row["actual_cost"] is not None else None,
            settled_at=datetime.fromisoformat(row["settled_at"]) if row["settled_at"] else None,
            actual_cost_basis=row["actual_cost_basis"] if "actual_cost_basis" in row.keys() else None,
        )

    def add_policy(self, policy: ProviderUsagePolicy) -> ProviderUsagePolicy:
        if not isinstance(policy, ProviderUsagePolicy):
            raise TypeError("policy must be a ProviderUsagePolicy")
        if self._connection.in_transaction:
            raise RuntimeError("usage policy registration cannot start inside an active transaction")
        try:
            self._connection.execute(
                """
                INSERT INTO provider_usage_policies
                    (policy_id,business_id,provider_id,service_id,window_start,window_end,
                     unit_limit,spend_limit,currency,paid_usage_approved,approval_reference,active)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    policy.policy_id, policy.business_id, policy.provider_id,
                    policy.service_id, policy.window_start.isoformat(),
                    policy.window_end.isoformat(), policy.unit_limit,
                    str(policy.spend_limit), policy.currency,
                    int(policy.paid_usage_approved), policy.approval_reference,
                    int(policy.active),
                ),
            )
            self._connection.commit()
        except sqlite3.IntegrityError as exc:
            self._connection.rollback()
            raise UsagePolicyConflict(policy.policy_id) from exc
        return policy

    def get_policy(self, policy_id: str, *, business_id: str) -> ProviderUsagePolicy:
        row = self._connection.execute(
            "SELECT * FROM provider_usage_policies WHERE policy_id=? AND business_id=?",
            (policy_id, business_id),
        ).fetchone()
        if row is None:
            raise UsagePolicyNotFound(policy_id)
        return self._policy(row)

    def reserve(
        self, *, policy_id: str, business_id: str, idempotency_key: str,
        units: int, reserved_cost: Decimal, currency: str,
        occurred_at: datetime, reservation_id: str, reject_existing: bool = False,
        audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation:
        if not isinstance(reject_existing, bool):
            raise ValueError("reject_existing must be boolean")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 256:
            raise ValueError("idempotency_key must be non-empty text <=256 characters")
        if not isinstance(reservation_id, str) or not reservation_id.strip() or len(reservation_id) > 128:
            raise ValueError("reservation_id must be non-empty text <=128 characters")
        if isinstance(units, bool) or not isinstance(units, int) or units < 1:
            raise ValueError("units must be a positive integer")
        cost = _decimal(reserved_cost, "reserved_cost")
        if not isinstance(currency, str) or len(currency) != 3 or currency.upper() != currency:
            raise ValueError("currency must be a three-letter uppercase code")
        instant = _aware(occurred_at, "occurred_at")
        if self._connection.in_transaction:
            raise RuntimeError("usage reservation cannot start inside an active transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            policy_row = self._connection.execute(
                "SELECT * FROM provider_usage_policies WHERE policy_id=? AND business_id=?",
                (policy_id, business_id),
            ).fetchone()
            if policy_row is None:
                raise UsagePolicyNotFound(policy_id)
            policy = self._policy(policy_row)
            if not policy.active:
                raise UsageControlError("usage policy is inactive")
            if not policy.window_start <= instant < policy.window_end:
                raise UsageControlError("usage is outside the policy window")
            if currency != policy.currency:
                raise UsageControlError("usage currency must match the policy currency")
            if cost > 0:
                if not policy.paid_usage_approved:
                    raise PaidUsageNotApproved("paid usage requires explicit approval; automatic paid fallback is disabled")
                if self._approval_verifier is None:
                    raise PaidUsageNotApproved("paid usage requires a configured Foundation approval verifier")
                try:
                    verified = self._approval_verifier(policy)
                except Exception as exc:
                    raise PaidUsageNotApproved("Foundation approval verification failed; paid usage is denied") from exc
                if verified is not True:
                    raise PaidUsageNotApproved("the referenced Foundation Owner approval is missing, mismatched, or not approved")
            existing = self._connection.execute(
                "SELECT * FROM provider_usage_reservations WHERE business_id=? AND idempotency_key=?",
                (business_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                item = self._reservation(existing)
                if (
                    item.policy_id != policy_id or item.units != units
                    or item.reserved_cost != cost or item.currency != currency
                ):
                    raise UsageIdempotencyConflict(idempotency_key)
                if reject_existing:
                    raise UsageReservationAlreadyExists(item.reservation_id)
                self._connection.commit()
                return item
            usage_rows = self._connection.execute(
                """
                SELECT status,units,reserved_cost,actual_units,actual_cost
                FROM provider_usage_reservations WHERE policy_id=?
                """,
                (policy_id,),
            ).fetchall()
            committed_units = 0
            committed_spend = Decimal("0")
            for usage_row in usage_rows:
                if usage_row["status"] in {UsageReservationStatus.SETTLED.value, UsageReservationStatus.RECONCILIATION_REQUIRED.value}:
                    committed_units += int(usage_row["actual_units"] or 0)
                    committed_spend += Decimal(usage_row["actual_cost"] or "0")
                elif usage_row["status"] == UsageReservationStatus.RESERVED.value:
                    committed_units += int(usage_row["units"])
                    committed_spend += Decimal(usage_row["reserved_cost"])
            if committed_units + units > policy.unit_limit:
                raise UsageQuotaExceeded("provider usage quota would be exceeded")
            if committed_spend + cost > policy.spend_limit:
                raise UsageBudgetExceeded("provider spend limit would be exceeded")
            self._connection.execute(
                """
                INSERT INTO provider_usage_reservations
                    (reservation_id,policy_id,business_id,idempotency_key,units,reserved_cost,
                     currency,status,created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    reservation_id, policy_id, business_id, idempotency_key, units,
                    str(cost), currency, UsageReservationStatus.RESERVED.value,
                    instant.isoformat(),
                ),
            )
            row = self._connection.execute(
                "SELECT * FROM provider_usage_reservations WHERE reservation_id=?",
                (reservation_id,),
            ).fetchone()
            if audit_event is not None:
                required = ("event_id","group_id","company_id","business_id","actor_id","task_id","correlation_id",
                            "provider_id","service_id","tool_id","idempotency_key","payload_digest","currency")
                missing = tuple(k for k in required if not isinstance(audit_event.get(k), str) or not audit_event[k].strip())
                if missing: raise ValueError("reservation audit event is missing immutable metadata: " + ", ".join(missing))
                if (audit_event["event_id"] != f"provider-usage-reserved:{reservation_id}" or audit_event["business_id"] != business_id
                    or audit_event["provider_id"] != policy.provider_id or audit_event["service_id"] != policy.service_id
                    or audit_event["idempotency_key"] != idempotency_key or audit_event["currency"] != currency):
                    raise UsageControlError("reservation audit event does not match the exact policy and attempt")
                self._connection.execute(
                    """INSERT INTO provider_usage_audit_outbox
                       (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,correlation_id,
                        provider_id,service_id,tool_id,idempotency_key,payload_digest,provider_request_id,
                        provider_receipt_ref,actual_units,actual_cost,cost_basis,currency,outcome,created_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (audit_event["event_id"],reservation_id,audit_event["group_id"],audit_event["company_id"],business_id,
                     audit_event["actor_id"],audit_event["task_id"],audit_event["correlation_id"],policy.provider_id,policy.service_id,
                     audit_event["tool_id"],idempotency_key,audit_event["payload_digest"],"not_started","not_available",0,"0","UNKNOWN",currency,
                     "reservation_recorded",instant.isoformat()),
                )
            self._connection.commit()
            return self._reservation(row)
        except Exception:
            self._connection.rollback()
            raise

    def settle(
        self, reservation_id: str, *, business_id: str, actual_units: int,
        actual_cost: Decimal, settled_at: datetime, cost_basis: str = "UNKNOWN",
        audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        cost = _decimal(actual_cost, "actual_cost")
        if cost_basis not in {"PROVIDER_REPORTED", "PROVIDER_ESTIMATE", "FIXED_RATE_ESTIMATE", "ZERO_COST", "UNKNOWN"}:
            raise ValueError("unsupported provider usage cost basis")
        instant = _aware(settled_at, "settled_at")
        if self._connection.in_transaction:
            raise RuntimeError("usage settlement cannot start inside an active transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            row = self._connection.execute(
                "SELECT * FROM provider_usage_reservations WHERE reservation_id=? AND business_id=?",
                (reservation_id, business_id),
            ).fetchone()
            if row is None:
                raise UsageReservationNotFound(reservation_id)
            item = self._reservation(row)
            if item.status != UsageReservationStatus.RESERVED:
                raise UsageControlError("only a reserved usage record can be settled")
            if actual_units > item.units or cost > item.reserved_cost:
                self._connection.execute(
                    """UPDATE provider_usage_reservations
                       SET status=?,actual_units=?,actual_cost=?,settled_at=?,actual_cost_basis=?
                       WHERE reservation_id=? AND business_id=? AND status=?""",
                    (UsageReservationStatus.RECONCILIATION_REQUIRED.value,
                     actual_units, str(cost), instant.isoformat(), cost_basis, reservation_id,
                     business_id, UsageReservationStatus.RESERVED.value),
                )
                self._connection.commit()
                raise UsageSettlementExceeded(reservation_id)
            if audit_event is not None:
                required = (
                    "event_id", "group_id", "company_id", "business_id", "actor_id",
                    "task_id", "correlation_id", "provider_id", "service_id", "tool_id",
                    "idempotency_key", "payload_digest", "provider_request_id",
                    "provider_receipt_ref", "cost_basis", "currency", "outcome",
                )
                missing = tuple(
                    key for key in required
                    if not isinstance(audit_event.get(key), str) or not audit_event[key].strip()
                )
                if missing:
                    raise ValueError(
                        "settlement audit event is missing required immutable metadata: "
                        + ", ".join(missing)
                    )
                if (
                    audit_event["business_id"] != business_id
                    or audit_event["idempotency_key"] != item.idempotency_key
                    or audit_event["currency"] != item.currency
                    or audit_event["cost_basis"] != cost_basis
                    or audit_event["provider_id"] == ""
                ):
                    raise UsageControlError("settlement audit event does not match the reserved attempt")
                if isinstance(actual_units, bool) or not isinstance(actual_units, int):
                    raise ValueError("settlement audit units must be an integer")
                if audit_event["event_id"] != f"provider-usage-settled:{reservation_id}":
                    raise UsageControlError("settlement audit event ID must bind to the reservation")
                self._connection.execute(
                    """
                    INSERT INTO provider_usage_audit_outbox
                    (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,
                     correlation_id,provider_id,service_id,tool_id,idempotency_key,payload_digest,
                     provider_request_id,provider_receipt_ref,actual_units,actual_cost,cost_basis,currency,
                     outcome,created_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        audit_event["event_id"], reservation_id, audit_event["group_id"],
                        audit_event["company_id"], business_id, audit_event["actor_id"],
                        audit_event["task_id"], audit_event["correlation_id"],
                        audit_event["provider_id"], audit_event["service_id"],
                        audit_event["tool_id"], audit_event["idempotency_key"],
                        audit_event["payload_digest"], audit_event["provider_request_id"],
                        audit_event["provider_receipt_ref"], actual_units, str(cost), cost_basis,
                        item.currency, audit_event["outcome"], instant.isoformat(),
                    ),
                )
            self._connection.execute(
                """
                UPDATE provider_usage_reservations
                SET status=?,actual_units=?,actual_cost=?,settled_at=?,actual_cost_basis=?
                WHERE reservation_id=? AND business_id=? AND status=?
                """,
                (
                    UsageReservationStatus.SETTLED.value, actual_units, str(cost),
                    instant.isoformat(), cost_basis, reservation_id, business_id,
                    UsageReservationStatus.RESERVED.value,
                ),
            )
            updated = self._connection.execute(
                "SELECT * FROM provider_usage_reservations WHERE reservation_id=? AND business_id=?",
                (reservation_id, business_id),
            ).fetchone()
            self._connection.commit()
            return self._reservation(updated)
        except Exception:
            self._connection.rollback()
            raise

    def release_before_invocation(self, reservation_id: str, *, business_id: str,
                                  audit_event: Mapping[str, str]) -> UsageReservation:
        """Atomically release only an exact reservation before provider entry."""
        required = ("event_id","group_id","company_id","business_id","actor_id","task_id","correlation_id",
                    "provider_id","service_id","tool_id","idempotency_key","payload_digest","currency")
        missing = tuple(k for k in required if not isinstance(audit_event.get(k), str) or not audit_event[k].strip())
        if missing: raise ValueError("pre-invocation audit metadata is incomplete: " + ", ".join(missing))
        if audit_event["business_id"] != business_id or audit_event["event_id"] != f"provider-usage-not-invoked:{reservation_id}":
            raise UsageControlError("pre-invocation release audit does not match exact reservation")
        if self._connection.in_transaction: raise RuntimeError("pre-invocation release cannot nest inside another transaction")
        now = datetime.now(timezone.utc)
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            row = self._connection.execute(
                """SELECT r.*,p.provider_id,p.service_id FROM provider_usage_reservations r
                   JOIN provider_usage_policies p ON p.policy_id=r.policy_id
                   WHERE r.reservation_id=? AND r.business_id=?""",(reservation_id,business_id),
            ).fetchone()
            if row is None: raise UsageReservationNotFound(reservation_id)
            item = self._reservation(row)
            if item.status != UsageReservationStatus.RESERVED: raise UsageControlError("only RESERVED usage can be released before provider invocation")
            if (item.idempotency_key != audit_event["idempotency_key"] or item.currency != audit_event["currency"]
                or row["provider_id"] != audit_event["provider_id"] or row["service_id"] != audit_event["service_id"]):
                raise UsageControlError("pre-invocation audit identity differs from reservation")
            reserved_event = self._connection.execute(
                """SELECT * FROM provider_usage_audit_outbox
                   WHERE reservation_id=? AND business_id=? AND outcome='reservation_recorded'
                   ORDER BY created_at,event_id LIMIT 1""", (reservation_id,business_id),
            ).fetchone()
            if reserved_event is None:
                raise UsageControlError("original atomic reservation audit event is missing")
            for key in ("group_id","company_id","actor_id","task_id","correlation_id","provider_id",
                        "service_id","tool_id","idempotency_key","payload_digest","currency"):
                if str(reserved_event[key]) != str(audit_event[key]):
                    raise UsageControlError("pre-invocation release identity differs from the original reservation audit")
            changed = self._connection.execute(
                """UPDATE provider_usage_reservations SET status='RELEASED'
                   WHERE reservation_id=? AND business_id=? AND status='RESERVED'""",(reservation_id,business_id),
            ).rowcount
            if changed != 1: raise UsageControlError("pre-invocation release compare-and-set failed")
            self._connection.execute(
                """INSERT INTO provider_usage_audit_outbox
                   (event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,correlation_id,
                    provider_id,service_id,tool_id,idempotency_key,payload_digest,provider_request_id,
                    provider_receipt_ref,actual_units,actual_cost,cost_basis,currency,outcome,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (audit_event["event_id"],reservation_id,audit_event["group_id"],audit_event["company_id"],business_id,
                 audit_event["actor_id"],audit_event["task_id"],audit_event["correlation_id"],audit_event["provider_id"],
                 audit_event["service_id"],audit_event["tool_id"],audit_event["idempotency_key"],audit_event["payload_digest"],
                 "not_invoked","not_applicable",0,"0","UNKNOWN",item.currency,"released_before_invocation",now.isoformat()),
            )
            updated=self._connection.execute("SELECT * FROM provider_usage_reservations WHERE reservation_id=? AND business_id=?",(reservation_id,business_id)).fetchone()
            self._connection.commit()
            return self._reservation(updated)
        except Exception:
            self._connection.rollback(); raise

    def release(self, reservation_id: str, *, business_id: str) -> bool:
        if self._connection.in_transaction:
            raise RuntimeError("usage release cannot start inside an active transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            row = self._connection.execute(
                "SELECT status FROM provider_usage_reservations WHERE reservation_id=? AND business_id=?",
                (reservation_id, business_id),
            ).fetchone()
            if row is None:
                raise UsageReservationNotFound(reservation_id)
            if row["status"] != UsageReservationStatus.RESERVED.value:
                self._connection.commit()
                return False
            self._connection.execute(
                "UPDATE provider_usage_reservations SET status=? WHERE reservation_id=? AND business_id=? AND status=?",
                (
                    UsageReservationStatus.RELEASED.value, reservation_id, business_id,
                    UsageReservationStatus.RESERVED.value,
                ),
            )
            self._connection.commit()
            return True
        except Exception:
            self._connection.rollback()
            raise

    def get_reservation(self, reservation_id: str, *, business_id: str) -> UsageReservation:
        row = self._connection.execute(
            "SELECT * FROM provider_usage_reservations WHERE reservation_id=? AND business_id=?",
            (reservation_id, business_id),
        ).fetchone()
        if row is None:
            raise UsageReservationNotFound(reservation_id)
        return self._reservation(row)


    def pending_provider_usage_audit_outbox(self, *, limit: int = 100) -> tuple[dict[str, str], ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self._connection.execute(
            """SELECT * FROM provider_usage_audit_outbox
               WHERE delivered_at IS NULL ORDER BY created_at,event_id LIMIT ?""",
            (limit,),
        ).fetchall()
        return tuple(dict(row) for row in rows)

    def get_provider_usage_audit_outbox_event(
        self, event_id: str, *, business_id: str,
    ) -> dict[str, object] | None:
        """Read one immutable usage-audit event by exact event and Business identity."""
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        row = self._connection.execute(
            "SELECT * FROM provider_usage_audit_outbox WHERE event_id=? AND business_id=?",
            (event_id, business_id),
        ).fetchone()
        return dict(row) if row is not None else None

    def provider_usage_audit_outbox_health(self) -> tuple[int, int, datetime | None]:
        """Return payload-free pending/delivered counts and oldest pending time."""
        row = self._connection.execute(
            """SELECT
                SUM(CASE WHEN delivered_at IS NULL THEN 1 ELSE 0 END) AS pending_count,
                SUM(CASE WHEN delivered_at IS NOT NULL THEN 1 ELSE 0 END) AS delivered_count,
                MIN(CASE WHEN delivered_at IS NULL THEN created_at END) AS oldest_pending_at
            FROM provider_usage_audit_outbox"""
        ).fetchone()
        oldest = row["oldest_pending_at"]
        return (
            int(row["pending_count"] or 0),
            int(row["delivered_count"] or 0),
            datetime.fromisoformat(oldest) if oldest else None,
        )

    def acknowledge_provider_usage_audit_outbox(
        self, event_id: str, *, delivered_at: datetime | None = None,
    ) -> None:
        instant = _aware(delivered_at or datetime.now(timezone.utc), "delivered_at")
        if self._connection.in_transaction:
            raise RuntimeError("provider usage audit outbox acknowledgement cannot run inside an active transaction")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            cursor = self._connection.execute(
                """UPDATE provider_usage_audit_outbox SET delivered_at=?
                   WHERE event_id=? AND delivered_at IS NULL""",
                (instant.isoformat(), event_id),
            )
            if cursor.rowcount not in (0, 1):
                raise UsageControlError("provider usage audit outbox acknowledgement was not unique")
            self._connection.commit()
        except BaseException:
            if self._connection.in_transaction:
                self._connection.rollback()
            raise

    def snapshot(self, policy_id: str, *, business_id: str) -> UsageSnapshot:
        policy = self.get_policy(policy_id, business_id=business_id)
        usage_rows = self._connection.execute(
            """
            SELECT status,units,reserved_cost,actual_units,actual_cost
            FROM provider_usage_reservations WHERE policy_id=?
            """,
            (policy_id,),
        ).fetchall()
        units = 0
        spend = Decimal("0")
        for usage_row in usage_rows:
            if usage_row["status"] in {UsageReservationStatus.SETTLED.value, UsageReservationStatus.RECONCILIATION_REQUIRED.value}:
                units += int(usage_row["actual_units"] or 0)
                spend += Decimal(usage_row["actual_cost"] or "0")
            elif usage_row["status"] == UsageReservationStatus.RESERVED.value:
                units += int(usage_row["units"])
                spend += Decimal(usage_row["reserved_cost"])
        return UsageSnapshot(
            policy_id=policy.policy_id,
            business_id=policy.business_id,
            provider_id=policy.provider_id,
            service_id=policy.service_id,
            window_start=policy.window_start,
            window_end=policy.window_end,
            unit_limit=policy.unit_limit,
            units_committed=units,
            units_remaining=max(0, policy.unit_limit - units),
            spend_limit=policy.spend_limit,
            spend_committed=spend,
            spend_remaining=max(Decimal("0"), policy.spend_limit - spend),
            currency=policy.currency,
            paid_usage_approved=policy.paid_usage_approved,
            approval_reference=policy.approval_reference,
        )
