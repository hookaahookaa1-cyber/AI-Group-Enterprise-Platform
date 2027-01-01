"""PostgreSQL adapter for the shared Group provider usage quota/spend guard.

This is distinct from TIA's LOCAL/FREE model invocation quota. The caller owns
the psycopg connection; each operation owns a short transaction. No provider
execution, price discovery, payment or approval is performed here.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Callable, Mapping

from .usage import (
    PaidUsageNotApproved, ProviderUsagePolicy, UsageBudgetExceeded,
    UsageControlError, UsageIdempotencyConflict, UsagePolicyConflict,
    UsagePolicyNotFound, UsageQuotaExceeded, UsageReservation,
    UsageReservationAlreadyExists, UsageReservationNotFound,
    UsageReservationStatus, UsageSettlementExceeded, UsageSnapshot,
    _aware, _decimal,
)


class PostgreSQLProviderUsageGuard:
    """Atomic Business-scoped provider quota and spend reservations."""

    _POLICY = ("policy_id,business_id,provider_id,service_id,window_start,window_end,"
               "unit_limit,spend_limit,currency,paid_usage_approved,approval_reference,active")
    _RESERVATION = ("reservation_id,policy_id,business_id,idempotency_key,units,reserved_cost,"
                    "currency,status,created_at,actual_units,actual_cost,settled_at,actual_cost_basis")
    _OUTBOX = ("event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,correlation_id,"
               "provider_id,service_id,tool_id,idempotency_key,payload_digest,provider_request_id,"
               "provider_receipt_ref,actual_units,actual_cost,cost_basis,currency,outcome,created_at")

    def __init__(self, connection: Any, *,
                 approval_verifier: Callable[[ProviderUsagePolicy], bool] | None = None) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(getattr(connection, "transaction", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        verifier_repository = getattr(approval_verifier, "_repository", None)
        verifier_connection = getattr(verifier_repository, "connection", None)
        if verifier_connection is not None and verifier_connection is not connection:
            raise ValueError("Foundation approval verifier must use the exact usage connection")
        self._connection = connection
        self._approval_verifier = approval_verifier

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _policy(row) -> ProviderUsagePolicy:
        return ProviderUsagePolicy(
            policy_id=row[0], business_id=row[1], provider_id=row[2], service_id=row[3],
            window_start=row[4], window_end=row[5], unit_limit=row[6],
            spend_limit=Decimal(row[7]), currency=row[8],
            paid_usage_approved=row[9], approval_reference=row[10], active=row[11],
        )

    @staticmethod
    def _reservation(row) -> UsageReservation:
        return UsageReservation(
            reservation_id=row[0], policy_id=row[1], business_id=row[2],
            idempotency_key=row[3], units=row[4], reserved_cost=Decimal(row[5]),
            currency=row[6], status=UsageReservationStatus(row[7]), created_at=row[8],
            actual_units=row[9], actual_cost=Decimal(row[10]) if row[10] is not None else None,
            settled_at=row[11], actual_cost_basis=row[12],
        )

    def add_policy(self, policy: ProviderUsagePolicy) -> ProviderUsagePolicy:
        if not isinstance(policy, ProviderUsagePolicy):
            raise TypeError("policy must be a ProviderUsagePolicy")
        try:
            with self._connection.transaction():
                with self._connection.cursor() as cur:
                    cur.execute(
                        f"INSERT INTO provider_usage_policies ({self._POLICY}) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (policy.policy_id, policy.business_id, policy.provider_id, policy.service_id,
                         policy.window_start, policy.window_end, policy.unit_limit, policy.spend_limit,
                         policy.currency, policy.paid_usage_approved, policy.approval_reference, policy.active),
                    )
        except Exception as exc:
            if getattr(exc, "sqlstate", None) == "23505":
                raise UsagePolicyConflict(policy.policy_id) from exc
            raise
        return policy

    def get_policy(self, policy_id: str, *, business_id: str) -> ProviderUsagePolicy:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._POLICY} FROM provider_usage_policies WHERE policy_id=%s AND business_id=%s",
                    (policy_id, business_id),
                )
                row = cur.fetchone()
        if row is None:
            raise UsagePolicyNotFound(policy_id)
        return self._policy(row)

    def _verify_paid_usage(self, policy: ProviderUsagePolicy, cost: Decimal) -> None:
        if cost <= 0:
            return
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

    @staticmethod
    def _validate_audit_event(audit_event: Mapping[str, str], required: tuple[str, ...]) -> None:
        missing = tuple(k for k in required if not isinstance(audit_event.get(k), str) or not audit_event[k].strip())
        if missing:
            raise ValueError("provider usage audit event is missing required immutable metadata: " + ", ".join(missing))

    def reserve(
        self, *, policy_id: str, business_id: str, idempotency_key: str,
        units: int, reserved_cost: Decimal, currency: str, occurred_at: datetime,
        reservation_id: str, reject_existing: bool = False,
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
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._POLICY} FROM provider_usage_policies "
                    "WHERE policy_id=%s AND business_id=%s FOR UPDATE",
                    (policy_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise UsagePolicyNotFound(policy_id)
                policy = self._policy(row)
                if not policy.active:
                    raise UsageControlError("usage policy is inactive")
                if not policy.window_start <= instant < policy.window_end:
                    raise UsageControlError("usage is outside the policy window")
                if currency != policy.currency:
                    raise UsageControlError("usage currency must match the policy currency")
                self._verify_paid_usage(policy, cost)
                cur.execute(
                    f"SELECT {self._RESERVATION} FROM provider_usage_reservations "
                    "WHERE business_id=%s AND idempotency_key=%s",
                    (business_id, idempotency_key),
                )
                existing = cur.fetchone()
                if existing is not None:
                    item = self._reservation(existing)
                    if (item.policy_id != policy_id or item.units != units
                        or item.reserved_cost != cost or item.currency != currency):
                        raise UsageIdempotencyConflict(idempotency_key)
                    if reject_existing:
                        raise UsageReservationAlreadyExists(item.reservation_id)
                    return item
                cur.execute(
                    "SELECT status,units,reserved_cost,actual_units,actual_cost "
                    "FROM provider_usage_reservations WHERE policy_id=%s FOR UPDATE",
                    (policy_id,),
                )
                rows = cur.fetchall()
                committed_units = 0
                committed_spend = Decimal("0")
                for usage_row in rows:
                    if usage_row[0] in (UsageReservationStatus.SETTLED.value,
                                        UsageReservationStatus.RECONCILIATION_REQUIRED.value):
                        committed_units += int(usage_row[3] or 0)
                        committed_spend += Decimal(usage_row[4] or 0)
                    elif usage_row[0] == UsageReservationStatus.RESERVED.value:
                        committed_units += int(usage_row[1])
                        committed_spend += Decimal(usage_row[2])
                if committed_units + units > policy.unit_limit:
                    raise UsageQuotaExceeded("provider usage quota would be exceeded")
                if committed_spend + cost > policy.spend_limit:
                    raise UsageBudgetExceeded("provider spend limit would be exceeded")
                cur.execute(
                    f"INSERT INTO provider_usage_reservations ({self._RESERVATION}) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,'RESERVED',%s,NULL,NULL,NULL,NULL) "
                    f"RETURNING {self._RESERVATION}",
                    (reservation_id, policy_id, business_id, idempotency_key, units,
                     cost, currency, instant),
                )
                created = self._reservation(cur.fetchone())
                if audit_event is not None:
                    required = ("event_id","group_id","company_id","business_id","actor_id","task_id",
                                "correlation_id","provider_id","service_id","tool_id","idempotency_key",
                                "payload_digest","currency")
                    self._validate_audit_event(audit_event, required)
                    if (audit_event["event_id"] != f"provider-usage-reserved:{reservation_id}"
                        or audit_event["business_id"] != business_id or audit_event["provider_id"] != policy.provider_id
                        or audit_event["service_id"] != policy.service_id
                        or audit_event["idempotency_key"] != idempotency_key or audit_event["currency"] != currency):
                        raise UsageControlError("reservation audit event does not match the exact policy and attempt")
                    cur.execute(
                        f"INSERT INTO provider_usage_audit_outbox ({self._OUTBOX}) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0,0,'UNKNOWN',%s,'reservation_recorded',%s)",
                        (audit_event["event_id"], reservation_id, audit_event["group_id"], audit_event["company_id"],
                         business_id, audit_event["actor_id"], audit_event["task_id"], audit_event["correlation_id"],
                         policy.provider_id, policy.service_id, audit_event["tool_id"], idempotency_key,
                         audit_event["payload_digest"], "not_started", "not_available", currency, instant),
                    )
                return created

    def settle(
        self, reservation_id: str, *, business_id: str, actual_units: int,
        actual_cost: Decimal, settled_at: datetime, cost_basis: str = "UNKNOWN", audit_event: Mapping[str, str] | None = None,
    ) -> UsageReservation:
        if isinstance(actual_units, bool) or not isinstance(actual_units, int) or actual_units < 0:
            raise ValueError("actual_units must be a non-negative integer")
        cost = _decimal(actual_cost, "actual_cost")
        if cost_basis not in {"PROVIDER_REPORTED", "PROVIDER_ESTIMATE", "FIXED_RATE_ESTIMATE", "ZERO_COST", "UNKNOWN"}:
            raise ValueError("unsupported provider usage cost basis")
        instant = _aware(settled_at, "settled_at")
        overrun = False
        result = None
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._RESERVATION} FROM provider_usage_reservations "
                    "WHERE reservation_id=%s AND business_id=%s FOR UPDATE",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise UsageReservationNotFound(reservation_id)
                item = self._reservation(row)
                if item.status != UsageReservationStatus.RESERVED:
                    raise UsageControlError("only a reserved usage record can be settled")
                if actual_units > item.units or cost > item.reserved_cost:
                    cur.execute(
                        """UPDATE provider_usage_reservations
                        SET status='RECONCILIATION_REQUIRED',actual_units=%s,actual_cost=%s,settled_at=%s,actual_cost_basis=%s
                        WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'""",
                        (actual_units, cost, instant, cost_basis, reservation_id, business_id),
                    )
                    overrun = True
                else:
                    if audit_event is not None:
                        required = ("event_id","group_id","company_id","business_id","actor_id","task_id",
                                    "correlation_id","provider_id","service_id","tool_id","idempotency_key",
                                    "payload_digest","provider_request_id","provider_receipt_ref","cost_basis","currency","outcome")
                        self._validate_audit_event(audit_event, required)
                        if (audit_event["business_id"] != business_id
                            or audit_event["idempotency_key"] != item.idempotency_key
                            or audit_event["currency"] != item.currency
                            or audit_event["cost_basis"] != cost_basis
                            or audit_event["event_id"] != f"provider-usage-settled:{reservation_id}"):
                            raise UsageControlError("settlement audit event does not match the reserved attempt")
                        cur.execute(
                            f"INSERT INTO provider_usage_audit_outbox ({self._OUTBOX}) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            (audit_event["event_id"], reservation_id, audit_event["group_id"], audit_event["company_id"],
                             business_id, audit_event["actor_id"], audit_event["task_id"], audit_event["correlation_id"],
                             audit_event["provider_id"], audit_event["service_id"], audit_event["tool_id"],
                             audit_event["idempotency_key"], audit_event["payload_digest"],
                             audit_event["provider_request_id"], audit_event["provider_receipt_ref"],
                             actual_units, cost, cost_basis, item.currency, audit_event["outcome"], instant),
                        )
                    cur.execute(
                        """UPDATE provider_usage_reservations
                        SET status='SETTLED',actual_units=%s,actual_cost=%s,settled_at=%s,actual_cost_basis=%s
                        WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'""",
                        (actual_units, cost, instant, cost_basis, reservation_id, business_id),
                    )
                    if cur.rowcount != 1:
                        raise UsageControlError("usage settlement compare-and-set failed")
                    cur.execute(
                        f"SELECT {self._RESERVATION} FROM provider_usage_reservations "
                        "WHERE reservation_id=%s AND business_id=%s",
                        (reservation_id, business_id),
                    )
                    result = self._reservation(cur.fetchone())
        if overrun:
            raise UsageSettlementExceeded(reservation_id)
        return result

    def release_before_invocation(self, reservation_id: str, *, business_id: str,
                                  audit_event: Mapping[str, str]) -> UsageReservation:
        required = ("event_id","group_id","company_id","business_id","actor_id","task_id","correlation_id",
                    "provider_id","service_id","tool_id","idempotency_key","payload_digest","currency")
        self._validate_audit_event(audit_event, required)
        if (audit_event["business_id"] != business_id
            or audit_event["event_id"] != f"provider-usage-not-invoked:{reservation_id}"):
            raise UsageControlError("pre-invocation release audit does not match exact reservation")
        now = datetime.now(timezone.utc)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT " + ",".join(f"r.{name}" for name in self._RESERVATION.split(",")) +
                    ",p.provider_id,p.service_id FROM provider_usage_reservations r "
                    "JOIN provider_usage_policies p ON p.policy_id=r.policy_id "
                    "WHERE r.reservation_id=%s AND r.business_id=%s FOR UPDATE OF r",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise UsageReservationNotFound(reservation_id)
                item = self._reservation(row[:13])
                provider_id, service_id = row[13], row[14]
                if item.status != UsageReservationStatus.RESERVED:
                    raise UsageControlError("only RESERVED usage can be released before provider invocation")
                if (item.idempotency_key != audit_event["idempotency_key"] or item.currency != audit_event["currency"]
                    or provider_id != audit_event["provider_id"] or service_id != audit_event["service_id"]):
                    raise UsageControlError("pre-invocation audit identity differs from reservation")
                cur.execute(
                    """SELECT group_id,company_id,actor_id,task_id,correlation_id,provider_id,service_id,
                              tool_id,idempotency_key,payload_digest,currency
                       FROM provider_usage_audit_outbox
                       WHERE reservation_id=%s AND business_id=%s AND outcome='reservation_recorded'
                       ORDER BY created_at,event_id LIMIT 1""",
                    (reservation_id, business_id),
                )
                reserved_event = cur.fetchone()
                if reserved_event is None:
                    raise UsageControlError("original atomic reservation audit event is missing")
                supplied = tuple(audit_event[k] for k in (
                    "group_id","company_id","actor_id","task_id","correlation_id","provider_id",
                    "service_id","tool_id","idempotency_key","payload_digest","currency",
                ))
                if tuple(str(x) for x in reserved_event) != tuple(str(x) for x in supplied):
                    raise UsageControlError("pre-invocation release identity differs from original reservation audit")
                cur.execute(
                    "UPDATE provider_usage_reservations SET status='RELEASED' "
                    "WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'",
                    (reservation_id, business_id),
                )
                if cur.rowcount != 1:
                    raise UsageControlError("pre-invocation release compare-and-set failed")
                cur.execute(
                    f"INSERT INTO provider_usage_audit_outbox ({self._OUTBOX}) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'not_invoked','not_applicable',0,0,'UNKNOWN',%s,'released_before_invocation',%s)",
                    (audit_event["event_id"], reservation_id, audit_event["group_id"], audit_event["company_id"],
                     business_id, audit_event["actor_id"], audit_event["task_id"], audit_event["correlation_id"],
                     audit_event["provider_id"], audit_event["service_id"], audit_event["tool_id"],
                     audit_event["idempotency_key"], audit_event["payload_digest"], item.currency, now),
                )
                cur.execute(
                    f"SELECT {self._RESERVATION} FROM provider_usage_reservations WHERE reservation_id=%s",
                    (reservation_id,),
                )
                return self._reservation(cur.fetchone())

    def release(self, reservation_id: str, *, business_id: str) -> bool:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT status FROM provider_usage_reservations "
                    "WHERE reservation_id=%s AND business_id=%s FOR UPDATE",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
                if row is None:
                    raise UsageReservationNotFound(reservation_id)
                if row[0] != UsageReservationStatus.RESERVED.value:
                    return False
                cur.execute(
                    "UPDATE provider_usage_reservations SET status='RELEASED' "
                    "WHERE reservation_id=%s AND business_id=%s AND status='RESERVED'",
                    (reservation_id, business_id),
                )
                return cur.rowcount == 1

    def get_reservation(self, reservation_id: str, *, business_id: str) -> UsageReservation:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    f"SELECT {self._RESERVATION} FROM provider_usage_reservations "
                    "WHERE reservation_id=%s AND business_id=%s",
                    (reservation_id, business_id),
                )
                row = cur.fetchone()
        if row is None:
            raise UsageReservationNotFound(reservation_id)
        return self._reservation(row)

    def pending_provider_usage_audit_outbox(self, *, limit: int = 100) -> tuple[dict[str, str], ...]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT event_id,reservation_id,group_id,company_id,business_id,actor_id,task_id,"
                    "correlation_id,provider_id,service_id,tool_id,idempotency_key,payload_digest,"
                    "provider_request_id,provider_receipt_ref,actual_units,actual_cost,cost_basis,"
                    "currency,outcome,created_at,delivered_at FROM provider_usage_audit_outbox "
                    "WHERE delivered_at IS NULL ORDER BY created_at,event_id LIMIT %s",
                    (limit,),
                )
                rows = cur.fetchall()
        columns = (
            "event_id","reservation_id","group_id","company_id","business_id","actor_id","task_id",
            "correlation_id","provider_id","service_id","tool_id","idempotency_key","payload_digest",
            "provider_request_id","provider_receipt_ref","actual_units","actual_cost","cost_basis","currency","outcome",
            "created_at","delivered_at",
        )
        return tuple(dict(zip(columns, row)) for row in rows)

    def get_provider_usage_audit_outbox_event(
        self, event_id: str, *, business_id: str,
    ) -> dict[str, object] | None:
        """Read one immutable usage-audit event by exact event and Business identity."""
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        columns = (
            "event_id","reservation_id","group_id","company_id","business_id","actor_id","task_id",
            "correlation_id","provider_id","service_id","tool_id","idempotency_key","payload_digest",
            "provider_request_id","provider_receipt_ref","actual_units","actual_cost","cost_basis",
            "currency","outcome","created_at","delivered_at",
        )
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT " + ",".join(columns) + " FROM provider_usage_audit_outbox "
                    "WHERE event_id=%s AND business_id=%s",
                    (event_id, business_id),
                )
                row = cur.fetchone()
        return dict(zip(columns, row)) if row is not None else None

    def provider_usage_audit_outbox_health(self) -> tuple[int, int, datetime | None]:
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """SELECT COUNT(*) FILTER (WHERE delivered_at IS NULL),
                              COUNT(*) FILTER (WHERE delivered_at IS NOT NULL),
                              MIN(created_at) FILTER (WHERE delivered_at IS NULL)
                       FROM provider_usage_audit_outbox"""
                )
                pending, delivered, oldest = cur.fetchone()
        return int(pending or 0), int(delivered or 0), oldest

    def acknowledge_provider_usage_audit_outbox(
        self, event_id: str, *, delivered_at: datetime | None = None,
    ) -> None:
        instant = _aware(delivered_at or datetime.now(timezone.utc), "delivered_at")
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "UPDATE provider_usage_audit_outbox SET delivered_at=%s "
                    "WHERE event_id=%s AND delivered_at IS NULL",
                    (instant, event_id),
                )
                if cur.rowcount not in (0, 1):
                    raise UsageControlError("provider usage audit outbox acknowledgement was not unique")

    def snapshot(self, policy_id: str, *, business_id: str) -> UsageSnapshot:
        policy = self.get_policy(policy_id, business_id=business_id)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    "SELECT status,units,reserved_cost,actual_units,actual_cost "
                    "FROM provider_usage_reservations WHERE policy_id=%s",
                    (policy_id,),
                )
                rows = cur.fetchall()
        units = 0
        spend = Decimal("0")
        for row in rows:
            if row[0] in (UsageReservationStatus.SETTLED.value,
                          UsageReservationStatus.RECONCILIATION_REQUIRED.value):
                units += int(row[3] or 0)
                spend += Decimal(row[4] or 0)
            elif row[0] == UsageReservationStatus.RESERVED.value:
                units += int(row[1])
                spend += Decimal(row[2])
        return UsageSnapshot(
            policy_id=policy.policy_id, business_id=policy.business_id,
            provider_id=policy.provider_id, service_id=policy.service_id,
            window_start=policy.window_start, window_end=policy.window_end,
            unit_limit=policy.unit_limit, units_committed=units,
            units_remaining=max(0, policy.unit_limit-units),
            spend_limit=policy.spend_limit, spend_committed=spend,
            spend_remaining=max(Decimal("0"), policy.spend_limit-spend),
            currency=policy.currency, paid_usage_approved=policy.paid_usage_approved,
            approval_reference=policy.approval_reference,
        )
