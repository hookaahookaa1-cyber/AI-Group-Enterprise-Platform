import asyncio
import sqlite3
import unittest
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from ai_group_platform.provider_execution import (
    GovernedProviderExecutor, ProviderAccountingFailed, ProviderInvocationNotStarted, ProviderOperationFailed, ProviderUsageReceipt,
)
from ai_group_platform.usage import (
    PaidUsageNotApproved, ProviderUsagePolicy, SQLiteProviderUsageGuard,
    UsageControlError, UsageReservationStatus, UsageReservationAlreadyExists,
)


class GovernedProviderExecutionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.guard = SQLiteProviderUsageGuard(self.db, approval_verifier=lambda policy: True)
        self.executor = GovernedProviderExecutor(self.guard)
        self.policy = ProviderUsagePolicy(
            policy_id="POLICY-SEARCH", business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=10,
            spend_limit=Decimal("1.00"), paid_usage_approved=True,
            approval_reference="TEST-OWNER-APPROVAL",
        )
        self.guard.add_policy(self.policy)

    def tearDown(self):
        self.db.close()

    def execute(self, **overrides):
        values = dict(
            policy_id=self.policy.policy_id, business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            idempotency_key="provider-job-1", units=2,
            reserved_cost=Decimal("0.20"), currency="USD",
            occurred_at=self.now, reservation_id="RSV-001",
            operation=lambda: {"items": 2},
            usage_meter=lambda result: (2, Decimal("0.15")),
            settled_at=self.now + timedelta(seconds=1),
        )
        values.update(overrides)
        return self.executor.execute(**values)

    def test_provider_call_is_reserved_first_then_settled_from_explicit_metering(self):
        receipt = self.execute()
        self.assertEqual(receipt.result, {"items": 2})
        self.assertEqual(receipt.reservation.status, UsageReservationStatus.RESERVED)
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)
        self.assertEqual(receipt.settlement.actual_cost, Decimal("0.15"))

    def test_policy_provider_or_service_mismatch_blocks_before_provider_call(self):
        called = []
        with self.assertRaises(UsageControlError):
            self.execute(provider_id="OTHER", operation=lambda: called.append(True))
        self.assertEqual(called, [])

    def test_ambiguous_provider_failure_retains_reservation_for_reconciliation(self):
        with self.assertRaises(ProviderOperationFailed) as raised:
            self.execute(operation=lambda: (_ for _ in ()).throw(TimeoutError("unknown outcome")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RESERVED)

    def test_meter_failure_retains_reservation_for_reconciliation(self):
        with self.assertRaises(ProviderAccountingFailed) as raised:
            self.execute(usage_meter=lambda result: (_ for _ in ()).throw(RuntimeError("meter unavailable")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RESERVED)

    def test_usage_overrun_is_recorded_and_blocks_future_reservations(self):
        with self.assertRaises(ProviderAccountingFailed) as raised:
            self.execute(usage_meter=lambda result: (2, Decimal("0.50")))
        item = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(item.status, UsageReservationStatus.RECONCILIATION_REQUIRED)
        self.assertEqual(item.actual_cost, Decimal("0.50"))
        snapshot = self.guard.snapshot(self.policy.policy_id, business_id="BUS-001")
        self.assertEqual(snapshot.spend_committed, Decimal("0.50"))
        with self.assertRaises(UsageControlError):
            self.guard.reserve(
                policy_id=self.policy.policy_id, business_id="BUS-001",
                idempotency_key="after-overrun", units=1,
                reserved_cost=Decimal("0.60"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-AFTER-OVERRUN",
            )

    def test_provider_operation_is_never_replayed_for_existing_idempotency_key(self):
        self.execute()
        called = []
        with self.assertRaises(UsageReservationAlreadyExists):
            self.execute(operation=lambda: called.append(True))
        self.assertEqual(called, [])

    def test_paid_provider_is_not_called_without_foundation_approval_verifier(self):
        paid_guard = SQLiteProviderUsageGuard(self.db)
        paid_policy = ProviderUsagePolicy(
            policy_id="POLICY-PAID", business_id="BUS-001",
            provider_id="AI-01", service_id="classification",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=5,
            spend_limit=Decimal("1.00"), paid_usage_approved=True,
            approval_reference="APR-1",
        )
        paid_guard.add_policy(paid_policy)
        executor = GovernedProviderExecutor(paid_guard)
        called = []
        with self.assertRaises(PaidUsageNotApproved):
            executor.execute(
                policy_id=paid_policy.policy_id, business_id="BUS-001",
                provider_id="AI-01", service_id="classification",
                idempotency_key="paid-attempt", units=1,
                reserved_cost=Decimal("0.10"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-PAID",
                operation=lambda: called.append(True),
                usage_meter=lambda result: (1, Decimal("0.10")),
            )
        self.assertEqual(called, [])


    def async_values(self, **overrides):
        async def operation():
            return {"provider_request_id": "REQ-REMOTE-1", "rows": 2}
        def receipt(result):
            return ProviderUsageReceipt(
                provider_id="SEARCH-01", service_id="company-search",
                attempt_id="async-provider-job-1",
                provider_request_id=result["provider_request_id"],
                units=2, actual_cost=Decimal("0.12"), currency="USD",
                provider_receipt_ref="meter:remote-1",
            )
        values = dict(
            policy_id=self.policy.policy_id, business_id="BUS-001",
            provider_id="SEARCH-01", service_id="company-search",
            idempotency_key="async-provider-job-1", units=2,
            reserved_cost=Decimal("0.20"), currency="USD",
            occurred_at=self.now, reservation_id="RSV-ASYNC-001",
            operation=operation, usage_receipt=receipt,
            settled_at=self.now + timedelta(seconds=1),
        )
        values.update(overrides)
        return values

    def test_async_provider_reserves_then_settles_from_typed_receipt(self):
        receipt = asyncio.run(self.executor.execute_async(**self.async_values()))
        self.assertEqual(receipt.settlement.status, UsageReservationStatus.SETTLED)
        self.assertEqual(receipt.settlement.actual_units, 2)
        self.assertEqual(receipt.settlement.actual_cost, Decimal("0.12"))
        self.assertEqual(receipt.usage_receipt.provider_receipt_ref, "meter:remote-1")

    def test_usage_reserved_audit_failure_releases_before_provider_entry(self):
        called = []
        async def fail_reserved_audit(outcome, reservation, receipt=None):
            if outcome == "usage_reserved":
                raise RuntimeError("Foundation audit unavailable")
        def release_event(reservation):
            return {
                "event_id": f"provider-usage-not-invoked:{reservation.reservation_id}",
                "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
                "actor_id": "tia.agent.discovery", "task_id": "TASK-1", "correlation_id": "corr-1",
                "provider_id": "SEARCH-01", "service_id": "company-search",
                "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
                "idempotency_key": reservation.idempotency_key, "payload_digest": "sha256:metadata",
                "currency": reservation.currency,
            }
        values = self.async_values(operation=lambda: called.append(True), usage_event=fail_reserved_audit,
                                   reservation_audit_event=lambda rid: {
                "event_id": f"provider-usage-reserved:{rid}", "group_id": "GROUP-1", "company_id": "COMPANY-1",
                "business_id": "BUS-001", "actor_id": "tia.agent.discovery", "task_id": "TASK-1",
                "correlation_id": "corr-1", "provider_id": "SEARCH-01", "service_id": "company-search",
                "tool_id": "tia.provider.discovery:SEARCH-01@1.0", "idempotency_key": "pre-audit-attempt",
                "payload_digest": "sha256:metadata", "currency": "USD",
            }, pre_invocation_release_audit_event=release_event,
            reservation_id="RSV-PRE-AUDIT-FAIL", idempotency_key="pre-audit-attempt")
        with self.assertRaises(ProviderInvocationNotStarted) as raised:
            asyncio.run(self.executor.execute_async(**values))
        self.assertEqual(called, [])
        stored = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.status, UsageReservationStatus.RELEASED)
        self.assertEqual({row["outcome"] for row in self.guard.pending_provider_usage_audit_outbox()},
                         {"reservation_recorded", "released_before_invocation"})

    def test_lost_release_commit_ack_is_accounting_ambiguous_not_not_started(self):
        called = []

        async def fail_reserved_audit(outcome, reservation, receipt=None):
            if outcome == "usage_reserved":
                raise RuntimeError("pre-invocation audit unavailable")

        def release_event(reservation):
            return {
                "event_id": f"provider-usage-not-invoked:{reservation.reservation_id}",
                "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
                "actor_id": "tia.agent.discovery", "task_id": "TASK-RELEASE-ACK",
                "correlation_id": "corr-release-ack", "provider_id": "SEARCH-01",
                "service_id": "company-search", "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
                "idempotency_key": reservation.idempotency_key,
                "payload_digest": "digest-release-ack", "currency": "USD",
            }

        def reserved_event(reservation_id):
            return {
                "event_id": f"provider-usage-reserved:{reservation_id}",
                "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
                "actor_id": "tia.agent.discovery", "task_id": "TASK-RELEASE-ACK",
                "correlation_id": "corr-release-ack", "provider_id": "SEARCH-01",
                "service_id": "company-search", "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
                "idempotency_key": "async-provider-job-1",
                "payload_digest": "digest-release-ack", "currency": "USD",
            }

        original_release = self.guard.release_before_invocation

        def commit_then_lose_ack(reservation_id, *, business_id, audit_event):
            original_release(
                reservation_id, business_id=business_id, audit_event=audit_event,
            )
            raise RuntimeError("release commit acknowledgement lost")

        self.guard.release_before_invocation = commit_then_lose_ack

        async def operation():
            called.append(True)
            return {"provider_request_id": "must-not-run"}

        with self.assertRaises(ProviderAccountingFailed) as raised:
            asyncio.run(self.executor.execute_async(**self.async_values(
                operation=operation, usage_event=fail_reserved_audit,
                reservation_audit_event=reserved_event,
                pre_invocation_release_audit_event=release_event,
            )))
        self.assertEqual(raised.exception.reservation_id, "RSV-ASYNC-001")
        self.assertEqual(called, [])
        stored = self.guard.get_reservation("RSV-ASYNC-001", business_id="BUS-001")
        # The underlying transaction committed, but the caller lost its acknowledgement.
        # It must surface UNKNOWN/RECONCILIATION_REQUIRED rather than claim NOT_STARTED.
        self.assertEqual(stored.status, UsageReservationStatus.RELEASED)

    def test_pre_invocation_audit_cancellation_releases_without_calling_provider(self):
        called = []
        async def cancel_audit(outcome, reservation, receipt=None):
            if outcome == "usage_reserved":
                raise asyncio.CancelledError()
        def reserved_event(rid):
            return {"event_id":f"provider-usage-reserved:{rid}","group_id":"GROUP-1","company_id":"COMPANY-1",
                    "business_id":"BUS-001","actor_id":"tia.agent.discovery","task_id":"TASK-CANCEL",
                    "correlation_id":"corr-cancel","provider_id":"SEARCH-01","service_id":"company-search",
                    "tool_id":"tia.provider.discovery:SEARCH-01@1.0","idempotency_key":"cancel-attempt",
                    "payload_digest":"digest-cancel","currency":"USD"}
        def release_event(reservation):
            return {**reserved_event(reservation.reservation_id),
                    "event_id":f"provider-usage-not-invoked:{reservation.reservation_id}",
                    "idempotency_key":reservation.idempotency_key,"currency":reservation.currency}
        values=self.async_values(reservation_id="RSV-CANCEL-AUDIT",idempotency_key="cancel-attempt",
            operation=lambda: called.append(True),usage_event=cancel_audit,
            reservation_audit_event=reserved_event,pre_invocation_release_audit_event=release_event)
        with self.assertRaises(ProviderInvocationNotStarted):
            asyncio.run(self.executor.execute_async(**values))
        self.assertEqual(called,[])
        self.assertEqual(self.guard.get_reservation("RSV-CANCEL-AUDIT",business_id="BUS-001").status,
                         UsageReservationStatus.RELEASED)

    def test_pre_invocation_release_rejects_changed_tool_identity(self):
        base={"group_id":"GROUP-1","company_id":"COMPANY-1","business_id":"BUS-001",
              "actor_id":"tia.agent.discovery","task_id":"TASK-WRONG","correlation_id":"corr-wrong",
              "provider_id":"SEARCH-01","service_id":"company-search","tool_id":"tia.provider.discovery:SEARCH-01@1.0",
              "idempotency_key":"wrong-tool-attempt","payload_digest":"digest-wrong","currency":"USD"}
        self.guard.reserve(policy_id=self.policy.policy_id,business_id="BUS-001",idempotency_key="wrong-tool-attempt",
            units=1,reserved_cost=Decimal("0.20"),currency="USD",occurred_at=self.now,
            reservation_id="RSV-WRONG-TOOL",reject_existing=True,
            audit_event={**base,"event_id":"provider-usage-reserved:RSV-WRONG-TOOL"})
        with self.assertRaises(UsageControlError):
            self.guard.release_before_invocation("RSV-WRONG-TOOL",business_id="BUS-001",
                audit_event={**base,"tool_id":"tia.provider.website:OTHER@1.0",
                             "event_id":"provider-usage-not-invoked:RSV-WRONG-TOOL"})
        self.assertEqual(self.guard.get_reservation("RSV-WRONG-TOOL",business_id="BUS-001").status,
                         UsageReservationStatus.RESERVED)

    def test_pre_invocation_release_rejects_every_changed_immutable_identity_field(self):
        fields = (
            "group_id", "company_id", "actor_id", "task_id", "correlation_id",
            "provider_id", "service_id", "tool_id", "idempotency_key",
            "payload_digest", "currency", "business_id",
        )
        for index, field in enumerate(fields):
            with self.subTest(field=field):
                reservation_id = f"RSV-IDENTITY-{index}"
                attempt_id = f"attempt-identity-{index}"
                original = {
                    "group_id": "GROUP-1", "company_id": "COMPANY-1",
                    "business_id": "BUS-001", "actor_id": "tia.agent.discovery",
                    "task_id": f"TASK-{index}", "correlation_id": f"corr-{index}",
                    "provider_id": "SEARCH-01", "service_id": "company-search",
                    "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
                    "idempotency_key": attempt_id, "payload_digest": f"digest-{index}",
                    "currency": "USD",
                }
                self.guard.reserve(
                    policy_id=self.policy.policy_id, business_id="BUS-001",
                    idempotency_key=attempt_id, units=1, reserved_cost=Decimal("0.20"),
                    currency="USD", occurred_at=self.now, reservation_id=reservation_id,
                    reject_existing=True,
                    audit_event={
                        **original, "event_id": f"provider-usage-reserved:{reservation_id}",
                    },
                )
                changed = dict(original)
                changed[field] = "BUS-OTHER" if field == "business_id" else "CHANGED"
                release_event = {
                    **changed, "event_id": f"provider-usage-not-invoked:{reservation_id}",
                }
                with self.assertRaises(UsageControlError):
                    self.guard.release_before_invocation(
                        reservation_id, business_id=changed["business_id"],
                        audit_event=release_event,
                    )
                stored = self.guard.get_reservation(reservation_id, business_id="BUS-001")
                self.assertEqual(stored.status, UsageReservationStatus.RESERVED)
                self.guard.release(reservation_id, business_id="BUS-001")

    def test_reservation_audit_outbox_insert_failure_rolls_back_reservation(self):
        self.db.execute("""
            CREATE TRIGGER reject_provider_usage_reservation_audit
            BEFORE INSERT ON provider_usage_audit_outbox
            BEGIN SELECT RAISE(ABORT, 'reservation audit outbox unavailable'); END
        """)
        event = {
            "event_id": "provider-usage-reserved:RSV-ATOMIC",
            "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
            "actor_id": "tia.agent.discovery", "task_id": "TASK-ATOMIC",
            "correlation_id": "corr-atomic", "provider_id": "SEARCH-01",
            "service_id": "company-search", "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
            "idempotency_key": "attempt-atomic", "payload_digest": "digest-atomic",
            "currency": "USD",
        }
        with self.assertRaises(sqlite3.IntegrityError):
            self.guard.reserve(
                policy_id=self.policy.policy_id, business_id="BUS-001",
                idempotency_key="attempt-atomic", units=1,
                reserved_cost=Decimal("0.20"), currency="USD",
                occurred_at=self.now, reservation_id="RSV-ATOMIC",
                reject_existing=True, audit_event=event,
            )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM provider_usage_reservations WHERE reservation_id='RSV-ATOMIC'"
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM provider_usage_audit_outbox WHERE reservation_id='RSV-ATOMIC'"
            ).fetchone()[0],
            0,
        )

    def test_concurrent_pre_invocation_release_has_exactly_one_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/provider-usage-release-race.sqlite3"
            first_db = sqlite3.connect(path, timeout=10, check_same_thread=False)
            first = SQLiteProviderUsageGuard(first_db, approval_verifier=lambda policy: True)
            first.add_policy(ProviderUsagePolicy(
                policy_id="POLICY-RACE", business_id="BUS-001",
                provider_id="SEARCH-01", service_id="company-search",
                window_start=self.now - timedelta(hours=1),
                window_end=self.now + timedelta(hours=1), unit_limit=10,
                spend_limit=Decimal("1.00"),
            ))
            reservation_id = "RSV-RACE"
            attempt_id = "attempt-race"
            base = {
                "group_id": "GROUP-1", "company_id": "COMPANY-1", "business_id": "BUS-001",
                "actor_id": "tia.agent.discovery", "task_id": "TASK-RACE",
                "correlation_id": "corr-race", "provider_id": "SEARCH-01",
                "service_id": "company-search", "tool_id": "tia.provider.discovery:SEARCH-01@1.0",
                "idempotency_key": attempt_id, "payload_digest": "digest-race", "currency": "USD",
            }
            first.reserve(
                policy_id="POLICY-RACE", business_id="BUS-001", idempotency_key=attempt_id,
                units=1, reserved_cost=Decimal("0"), currency="USD",
                occurred_at=self.now, reservation_id=reservation_id, reject_existing=True,
                audit_event={**base, "event_id": f"provider-usage-reserved:{reservation_id}"},
            )
            second_db = sqlite3.connect(path, timeout=10, check_same_thread=False)
            second = SQLiteProviderUsageGuard(second_db, approval_verifier=lambda policy: True)
            release_event = {
                **base, "event_id": f"provider-usage-not-invoked:{reservation_id}",
            }

            def release(guard):
                try:
                    guard.release_before_invocation(
                        reservation_id, business_id="BUS-001", audit_event=release_event,
                    )
                    return "released"
                except UsageControlError:
                    return "already_released"

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(release, (first, second)))
            self.assertEqual(outcomes.count("released"), 1)
            self.assertEqual(outcomes.count("already_released"), 1)
            self.assertEqual(
                first.get_reservation(reservation_id, business_id="BUS-001").status,
                UsageReservationStatus.RELEASED,
            )
            count = first_db.execute(
                "SELECT COUNT(*) FROM provider_usage_audit_outbox WHERE reservation_id=?",
                (reservation_id,),
            ).fetchone()[0]
            self.assertEqual(count, 2)
            second_db.close()
            first_db.close()

    def test_async_provider_timeout_retains_reservation_and_blocks_replay(self):
        async def timeout():
            raise TimeoutError("remote response lost")
        values = self.async_values(operation=timeout)
        with self.assertRaises(ProviderOperationFailed) as raised:
            asyncio.run(self.executor.execute_async(**values))
        stored = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.status, UsageReservationStatus.RESERVED)
        called = []
        values["operation"] = lambda: called.append(True)
        with self.assertRaises(UsageReservationAlreadyExists):
            asyncio.run(self.executor.execute_async(**values))
        self.assertEqual(called, [])

    def test_async_cancellation_retains_reservation(self):
        async def cancelled():
            raise asyncio.CancelledError()
        with self.assertRaises(ProviderOperationFailed) as raised:
            asyncio.run(self.executor.execute_async(**self.async_values(operation=cancelled)))
        stored = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.status, UsageReservationStatus.RESERVED)

    def test_async_missing_or_mismatched_receipt_retains_reservation(self):
        async def no_receipt(_result):
            return None
        with self.assertRaises(ProviderAccountingFailed) as raised:
            asyncio.run(self.executor.execute_async(**self.async_values(usage_receipt=no_receipt)))
        stored = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.status, UsageReservationStatus.RESERVED)

        async def wrong_provider(result):
            return ProviderUsageReceipt(
                provider_id="OTHER", service_id="company-search",
                attempt_id="async-provider-job-wrong", provider_request_id=result["provider_request_id"],
                units=1, actual_cost=Decimal("0.10"), currency="USD",
                provider_receipt_ref="meter:wrong",
            )
        with self.assertRaises(ProviderAccountingFailed):
            asyncio.run(self.executor.execute_async(**self.async_values(
                reservation_id="RSV-ASYNC-WRONG", idempotency_key="async-provider-job-wrong", usage_receipt=wrong_provider,
            )))

    def test_async_receipt_over_reservation_requires_reconciliation(self):
        async def over_meter(result):
            return ProviderUsageReceipt(
                provider_id="SEARCH-01", service_id="company-search",
                attempt_id="async-provider-job-1", provider_request_id=result["provider_request_id"],
                units=3, actual_cost=Decimal("0.25"), currency="USD",
                provider_receipt_ref="meter:over",
            )
        with self.assertRaises(ProviderAccountingFailed) as raised:
            asyncio.run(self.executor.execute_async(**self.async_values(usage_receipt=over_meter)))
        stored = self.guard.get_reservation(raised.exception.reservation_id, business_id="BUS-001")
        self.assertEqual(stored.status, UsageReservationStatus.RECONCILIATION_REQUIRED)

    def test_async_free_tier_still_reserves_quota_without_paid_approval(self):
        free_policy = ProviderUsagePolicy(
            policy_id="POLICY-FREE", business_id="BUS-001",
            provider_id="SEARCH-FREE", service_id="company-search",
            window_start=self.now - timedelta(hours=1),
            window_end=self.now + timedelta(hours=1), unit_limit=3,
            spend_limit=Decimal("0"), paid_usage_approved=False,
        )
        self.guard.add_policy(free_policy)
        async def operation():
            return {"provider_request_id": "FREE-REQ"}
        async def meter(result):
            return ProviderUsageReceipt(
                provider_id="SEARCH-FREE", service_id="company-search",
                attempt_id="free-attempt", provider_request_id=result["provider_request_id"],
                units=1, actual_cost=Decimal("0"), currency="USD",
                provider_receipt_ref="free-meter:1",
            )
        result = asyncio.run(self.executor.execute_async(
            policy_id="POLICY-FREE", business_id="BUS-001",
            provider_id="SEARCH-FREE", service_id="company-search",
            idempotency_key="free-attempt", units=1, reserved_cost=Decimal("0"),
            currency="USD", occurred_at=self.now, reservation_id="RSV-FREE",
            operation=operation, usage_receipt=meter,
        ))
        self.assertEqual(result.settlement.status, UsageReservationStatus.SETTLED)
        self.assertEqual(self.guard.snapshot("POLICY-FREE", business_id="BUS-001").units_committed, 1)



if __name__ == "__main__":
    unittest.main()
