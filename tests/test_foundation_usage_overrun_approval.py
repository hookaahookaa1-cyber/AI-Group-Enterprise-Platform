from dataclasses import FrozenInstanceError, replace
import unittest
from datetime import datetime, timezone, timedelta
import sqlite3

import pytest

from group_foundation.usage_overrun_approval import (
    ProviderUsageOverrunApproval,
    UsageOverrunApprovalState,
)


def artifact(**overrides):
    values = dict(
        artifact_id="overrun-approval-1",
        approval_request_id="approval-request-1",
        group_id="group-1",
        company_id="company-1",
        business_id="business-1",
        case_id="case-1",
        reservation_id="reservation-1",
        task_id="task-1",
        executor_role_id="agent-role-1",
        provider_id="provider-fake",
        provider_contract_version="v1",
        service_id="search",
        tool_id="tia.search",
        tool_contract_version="v1",
        tool_contract_ref="tia.search@v1|input-v1|output-v1",
        idempotency_key="task-1:search:attempt-1",
        payload_digest="a" * 64,
        receipt_digest="b" * 64,
        reserved_units=10,
        reserved_cost="1.00",
        actual_units=12,
        actual_cost="1.25",
        approved_max_units=15,
        approved_max_cost="2.00",
        currency="USD",
        created_at="2026-01-01T00:00:00Z",
        expires_at="2027-01-01T00:00:00Z",
        state=UsageOverrunApprovalState.APPROVED,
    )
    values.update(overrides)
    return ProviderUsageOverrunApproval(**values)


def test_exact_binding_and_approved_ceiling_are_retained():
    item = artifact()
    item.assert_exact_binding({
        "business_id": "business-1",
        "case_id": "case-1",
        "reservation_id": "reservation-1",
        "provider_contract_version": "v1",
        "receipt_digest": "b" * 64,
    })
    assert item.approved_max_cost == "2.00"
    assert item.actual_units == 12


def test_mismatched_binding_fails_closed():
    with pytest.raises(ValueError, match="binding mismatch"):
        artifact().assert_exact_binding({"case_id": "another-case"})


def test_immutable_artifact_cannot_be_mutated():
    item = artifact()
    with pytest.raises(FrozenInstanceError):
        item.approved_max_cost = "100.00"


@pytest.mark.parametrize("field,value", [
    ("reserved_units", True),
    ("reserved_units", 0),
    ("actual_units", 1.5),
    ("approved_max_units", -1),
    ("actual_cost", "NaN"),
    ("approved_max_cost", "Infinity"),
    ("currency", "usd"),
    ("payload_digest", "not-a-digest"),
    ("expires_at", "2027-01-01T00:00:00"),
])
def test_invalid_financial_or_identity_values_are_rejected(field, value):
    with pytest.raises(ValueError):
        artifact(**{field: value})


def test_approved_ceiling_cannot_be_below_actual_receipt():
    with pytest.raises(ValueError, match="cannot be below"):
        artifact(approved_max_cost="1.00")


def test_expired_or_revoked_approval_is_not_usable():
    item = artifact(expires_at="2026-01-02T00:00:00Z")
    assert not item.is_usable(now=datetime(2026, 1, 3, tzinfo=timezone.utc))

    revoked = artifact(
        state=UsageOverrunApprovalState.REVOKED,
        revoked_at="2026-01-01T12:00:00Z",
        revocation_reason="Owner revoked",
    )
    assert not revoked.is_usable(now=datetime(2026, 1, 1, tzinfo=timezone.utc))


def test_pending_artifact_is_not_usable_even_before_expiry():
    item = artifact(state=UsageOverrunApprovalState.PENDING)
    assert not item.is_usable(now=datetime(2026, 6, 1, tzinfo=timezone.utc))


def test_revocation_requires_timestamp_and_reason():
    with pytest.raises(ValueError, match="revocation requires"):
        artifact(state=UsageOverrunApprovalState.REVOKED)


def test_money_is_canonicalized_without_float_rounding():
    item = artifact(actual_cost="1.2500", approved_max_cost="2.000")
    assert item.actual_cost == "1.2500"
    assert item.approved_max_cost == "2.000"


def _seed_sqlite_foundation(repo):
    from group_foundation.models import Group, Company, Business, ApprovalRequestStatus
    from group_foundation.repository import ApprovalRequest
    repo.add_group(Group("group-1", "Group"))
    repo.add_company(Company("company-1", "group-1", "Company", "ACTIVE"))
    repo.add_business(Business("business-1", "group-1", "company-1", "Business", "ACTIVE"))
    repo.add_approval_request(ApprovalRequest(
        "approval-request-1", "provider.usage.overrun", "business:business-1",
        "requester-1", "preparer-1", ApprovalRequestStatus.DRAFT,
    ))


def _create_approved_foundation_artifact(repo, pending):
    from group_foundation.application import FoundationApplication
    from group_foundation.models import AssignmentStatus, Scope
    from group_foundation.usage_overrun_approval import USAGE_OVERRUN_APPROVAL_ACTION

    app = FoundationApplication(repo)
    app.create_group("group-1", "Group")
    app.create_company("company-1", "group-1", "Company")
    app.create_business("business-1", "group-1", "company-1", "Business")
    for employee_id in ("requester-1", "preparer-1", "reviewer-1"):
        app.create_employee(employee_id, employee_id)
    app.create_role("role-1", "Role")
    app.create_assignment(
        "assignment-1", "requester-1", "role-1",
        Scope("group-1", "company-1", "business-1"), AssignmentStatus.ASSIGNED,
    )
    app.create_permission_definition(
        permission_id=USAGE_OVERRUN_APPROVAL_ACTION,
        description="Owner-controlled exact-case provider usage overrun",
        owner_reserved=True, actor_id="OWNER",
    )
    app.transition_permission_definition(
        USAGE_OVERRUN_APPROVAL_ACTION, target="active", actor_id="OWNER",
    )
    app.create_authority_rule(
        rule_id="authority-1", action=USAGE_OVERRUN_APPROVAL_ACTION,
        scope_key="business:business-1", approver_type="OWNER_ONLY",
        independent_review_required=True, actor_id="OWNER",
    )
    app.transition_authority_rule("authority-1", target="active", actor_id="OWNER")
    _, created_artifact = app.create_provider_usage_overrun_approval_request(
        request_id=pending.approval_request_id, artifact=pending,
        requester_id="requester-1", preparer_id="preparer-1",
    )
    app.submit_approval_request(pending.approval_request_id, actor_id="requester-1")
    app.review_approval_request(
        pending.approval_request_id, reviewer_id="reviewer-1",
        approved=True, reason="Independent review completed",
    )
    return app, created_artifact


def test_sqlite_usage_overrun_approval_round_trips_and_transitions(tmp_path):
    from group_foundation.sqlite_repository import SQLiteRegistryRepository

    database = tmp_path / "foundation.db"
    repo = SQLiteRegistryRepository(database)
    pending = artifact(state=UsageOverrunApprovalState.PENDING)
    app, pending = _create_approved_foundation_artifact(repo, pending)
    reopened = None
    try:
        app.decide_approval_request(
            pending.approval_request_id, approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        approved = repo.provider_usage_overrun_approvals[pending.artifact_id]
        reopened = SQLiteRegistryRepository(database)
        assert reopened.provider_usage_overrun_approvals[pending.artifact_id] == approved

        app.revoke_provider_usage_overrun_approval(
            pending.artifact_id, actor_id="OWNER", reason="Owner revoked approval",
        )
        revoked = repo.provider_usage_overrun_approvals[pending.artifact_id]
        reopened.refresh()
        assert reopened.provider_usage_overrun_approvals[pending.artifact_id] == revoked
        assert not revoked.is_usable()
    finally:
        if reopened is not None:
            reopened.close()
        repo.close()


def test_repository_rejects_financial_binding_mutation(tmp_path):
    from dataclasses import replace
    from group_foundation.errors import InvalidRecordError
    from group_foundation.sqlite_repository import SQLiteRegistryRepository

    repo = SQLiteRegistryRepository(tmp_path / "foundation.db")
    _seed_sqlite_foundation(repo)
    pending = artifact(state=UsageOverrunApprovalState.PENDING)
    repo.add_provider_usage_overrun_approval(pending)
    with pytest.raises(InvalidRecordError, match="immutable"):
        repo.update_provider_usage_overrun_approval(replace(
            pending,
            approved_max_cost="99.00",
            state=UsageOverrunApprovalState.APPROVED,
        ))
    assert repo.provider_usage_overrun_approvals[pending.artifact_id] == pending


def test_repository_rejects_cross_business_approval_request_binding(tmp_path):
    from group_foundation.errors import InvalidRecordError
    from group_foundation.sqlite_repository import SQLiteRegistryRepository

    repo = SQLiteRegistryRepository(tmp_path / "foundation.db")
    _seed_sqlite_foundation(repo)
    pending = artifact(
        state=UsageOverrunApprovalState.PENDING,
        business_id="another-business",
    )
    with pytest.raises(InvalidRecordError, match="Business scope"):
        repo.add_provider_usage_overrun_approval(pending)


def test_sqlite_compare_and_set_rejects_stale_transition(tmp_path):
    from group_foundation.errors import InvalidRecordError
    from group_foundation.sqlite_repository import SQLiteRegistryRepository

    database = tmp_path / "foundation.db"
    first = SQLiteRegistryRepository(database)
    pending = artifact(state=UsageOverrunApprovalState.PENDING)
    app, pending = _create_approved_foundation_artifact(first, pending)
    stale = SQLiteRegistryRepository(database)
    try:
        app.decide_approval_request(
            pending.approval_request_id, approver_id="OWNER", approved=True,
            reason="Owner approves this exact case ceiling",
        )
        approved = first.provider_usage_overrun_approvals[pending.artifact_id]
        with pytest.raises(InvalidRecordError, match="Stale"):
            stale.update_provider_usage_overrun_approval(approved)
        stale.refresh()
        assert stale.provider_usage_overrun_approvals[pending.artifact_id].state == UsageOverrunApprovalState.APPROVED
    finally:
        stale.close()
        first.close()


class ProviderUsageOverrunApprovalAcceptanceTests(unittest.TestCase):
    def test_immutable_exact_binding_and_expiry(self):
        item = artifact()
        item.assert_exact_binding({
            "business_id": "business-1",
            "case_id": "case-1",
            "reservation_id": "reservation-1",
            "provider_contract_version": "v1",
            "receipt_digest": "b" * 64,
        })
        with self.assertRaises(FrozenInstanceError):
            item.approved_max_cost = "100.00"
        expired = artifact(expires_at="2026-01-02T00:00:00Z")
        self.assertFalse(expired.is_usable(now=datetime(2026, 1, 3, tzinfo=timezone.utc)))

    def test_boolean_and_zero_units_are_rejected(self):
        for invalid in (True, 0):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    artifact(reserved_units=invalid)

    def test_sqlite_reload_and_stale_compare_and_set(self):
        import tempfile
        from pathlib import Path
        from group_foundation.errors import InvalidRecordError
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "foundation.db"
            first = SQLiteRegistryRepository(database)
            pending = artifact(state=UsageOverrunApprovalState.PENDING)
            app, pending = _create_approved_foundation_artifact(first, pending)
            stale = SQLiteRegistryRepository(database)

            app.decide_approval_request(
                pending.approval_request_id, approver_id="OWNER", approved=True,
                reason="Owner approves this exact case ceiling",
            )
            approved = first.provider_usage_overrun_approvals[pending.artifact_id]
            with self.assertRaises(InvalidRecordError):
                stale.update_provider_usage_overrun_approval(approved)
            stale.refresh()
            reloaded = SQLiteRegistryRepository(database)
            self.assertEqual(
                UsageOverrunApprovalState.APPROVED,
                reloaded.provider_usage_overrun_approvals[pending.artifact_id].state,
            )
            first.close()
            stale.close()
            reloaded.close()

    def test_injected_repository_preserves_connection_and_transaction_ownership(self):
        from group_foundation.sqlite_repository import SQLiteRegistryRepository

        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE TABLE caller_state (value INTEGER)")
        connection.execute("BEGIN")
        connection.execute("INSERT INTO caller_state VALUES (1)")
        with self.assertRaisesRegex(RuntimeError, "active transaction"):
            SQLiteRegistryRepository(connection=connection)
        self.assertTrue(connection.in_transaction)
        connection.rollback()
        self.assertEqual(
            0, connection.execute("SELECT COUNT(*) FROM caller_state").fetchone()[0],
        )

        repository = SQLiteRegistryRepository(connection=connection)
        repository.close()
        self.assertEqual(1, connection.execute("SELECT 1").fetchone()[0])
        connection.close()
