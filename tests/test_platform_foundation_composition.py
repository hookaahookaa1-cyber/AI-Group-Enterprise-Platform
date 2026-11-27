import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.runtime import PlatformRuntime
from ai_group_platform.usage import PaidUsageNotApproved, ProviderUsagePolicy
from group_foundation.application import FoundationApplication
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.usage_approval import provider_usage_approval_action


class PlatformFoundationCompositionTests(unittest.TestCase):
    def test_shared_database_runtime_enforces_real_foundation_approval_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteRegistryRepository(Path(directory) / "platform.sqlite3")
            try:
                foundation = FoundationApplication(repository)
                foundation.create_group("G-1", "Group")
                foundation.create_company("C-1", "G-1", "Company")
                foundation.create_business("B-1", "G-1", "C-1", "Business")
                for employee_id in ("E-REQUESTER", "E-PREPARER", "E-REVIEWER"):
                    foundation.create_employee(employee_id, employee_id)

                action = provider_usage_approval_action("AI-01", "classification")
                foundation.create_permission_definition(
                    permission_id=action, description="Owner-approved paid provider usage",
                    owner_reserved=True, actor_id="OWNER",
                )
                foundation.transition_permission_definition(action, target="active", actor_id="OWNER")
                foundation.create_authority_rule(
                    rule_id="AR-PAID-1", action=action, scope_key="business:B-1",
                    approver_type="OWNER_ONLY", independent_review_required=True,
                    actor_id="OWNER",
                )
                foundation.transition_authority_rule("AR-PAID-1", target="active", actor_id="OWNER")

                runtime = PlatformRuntime.with_foundation(
                    repository.connection, consumer_name="foundation-composition-test",
                    contracts=EventContractRegistry(), handlers={},
                    foundation_application=foundation,
                )
                now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
                policy = ProviderUsagePolicy(
                    policy_id="POLICY-PAID", business_id="B-1", provider_id="AI-01",
                    service_id="classification", window_start=now - timedelta(hours=1),
                    window_end=now + timedelta(hours=1), unit_limit=3,
                    spend_limit=Decimal("2.00"), paid_usage_approved=True,
                    approval_reference="APR-PAID-1",
                )
                runtime.usage_guard.add_policy(policy)
                foundation.create_approval_request(
                    request_id="APR-PAID-1", action=action, business_id="B-1",
                    requester_id="E-REQUESTER", preparer_id="E-PREPARER",
                )
                foundation.submit_approval_request("APR-PAID-1", actor_id="E-REQUESTER")

                with self.assertRaises(PaidUsageNotApproved):
                    runtime.usage_guard.reserve(
                        policy_id=policy.policy_id, business_id="B-1",
                        idempotency_key="paid-before-review", units=1,
                        reserved_cost=Decimal("0.10"), currency="USD",
                        occurred_at=now, reservation_id="RSV-BEFORE-REVIEW",
                    )

                foundation.review_approval_request(
                    "APR-PAID-1", reviewer_id="E-REVIEWER", approved=True,
                    reason="Independent review complete",
                )
                foundation.decide_approval_request(
                    "APR-PAID-1", approver_id="OWNER", approved=True,
                    reason="Owner approved after independent review",
                )
                reservation = runtime.usage_guard.reserve(
                    policy_id=policy.policy_id, business_id="B-1",
                    idempotency_key="paid-after-owner-approval", units=1,
                    reserved_cost=Decimal("0.10"), currency="USD",
                    occurred_at=now, reservation_id="RSV-AFTER-APPROVAL",
                )
                self.assertEqual(reservation.reservation_id, "RSV-AFTER-APPROVAL")
            finally:
                repository.close()

    def test_composition_rejects_in_memory_or_separate_foundation_repository(self):
        from group_foundation.repository import InMemoryRegistryRepository
        from group_foundation.application import FoundationApplication
        import sqlite3

        db = sqlite3.connect(":memory:")
        try:
            foundation = FoundationApplication(InMemoryRegistryRepository())
            with self.assertRaisesRegex(ValueError, "exact same SQLite connection"):
                PlatformRuntime.with_foundation(
                    db, consumer_name="invalid-foundation", contracts=EventContractRegistry(),
                    handlers={}, foundation_application=foundation,
                )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
