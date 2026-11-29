from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timezone, timedelta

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
