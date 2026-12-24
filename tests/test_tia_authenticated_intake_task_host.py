from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from group_foundation.errors import AccessDeniedError
from group_foundation.models import Scope
from group_foundation.request_boundary import AuthenticatedRequest
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeHostError,
    AuthenticatedIntakeTaskHost,
    IntakeTaskSubmission,
)
from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition


@dataclass
class _RequestProvider:
    request: object

    def resolve_current_request(self):
        return self.request


class _RequestGuard:
    def __init__(self, context, *, fail=False):
        self.context = context
        self.fail = fail
        self.bound = []

    @contextmanager
    def bind(self, request):
        self.bound.append(request)
        if self.fail:
            raise AccessDeniedError("session is expired or revoked")
        yield self.context


class _Foundation:
    def __init__(self, *, deny=False):
        self.deny = deny
        self.checked = []

    def check_scope_access_as(self, context, *, permission, scope):
        self.checked.append((context, permission, scope))
        if self.deny:
            raise AccessDeniedError("scope denied")


class _ScopeReader:
    def __init__(self, scope):
        self.scope = scope
        self.read = []

    def resolve_signal_scope(self, context, signal_id):
        self.read.append((context, signal_id))
        return self.scope


class _NoDetailReads:
    def load_signal(self, *_args):
        raise AssertionError("Intake detail must not be read before scope authorization")

    def load_payload_field_mappings(self, *_args):
        raise AssertionError("payload mappings must not be read before scope authorization")

    def load_provenance_packet(self, *_args):
        raise AssertionError("D03 provenance must not be read before scope authorization")

    def load_current_approved_sources(self, *_args):
        raise AssertionError("D03 sources must not be read before scope authorization")

    def verify_evidence_readback(self, *_args):
        raise AssertionError("evidence must not be read before scope authorization")

    def build_task(self, *_args):
        raise AssertionError("task must not be built before scope authorization")


def _trusted_request():
    context = TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id="PRINCIPAL-1",
            employee_id="EMPLOYEE-1",
            issuer="issuer",
            subject="subject",
        ),
        authenticated_at="2026-12-23T20:00:00+00:00",
        authentication_method="test",
        expires_at=1_798_000_000,
        session_id="a" * 32,
    )
    return context, AuthenticatedRequest(context, "corr-123")


def _host(*, guard=None, foundation=None, scope_reader=None, provider=None, permission="tia.intake.task.enqueue"):
    context, request = _trusted_request()
    provider = provider or _RequestProvider(request)
    guard = guard or _RequestGuard(context)
    foundation = foundation or _Foundation()
    scope_reader = scope_reader or _ScopeReader(
        Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    )
    composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    object.__setattr__(composition, "task_store", SimpleNamespace(connection=None))
    host = AuthenticatedIntakeTaskHost(
        request_provider=provider,
        request_guard=guard,
        foundation=foundation,
        scope_reader=scope_reader,
        scope_permission=permission,
        intake_reader=_NoDetailReads(),
        d03_reader=_NoDetailReads(),
        task_factory=_NoDetailReads(),
        task_composition=composition,
        clock=lambda: __import__("datetime").datetime.fromisoformat(
            "2026-12-23T20:01:00+00:00"
        ),
    )
    return host, context, request, guard, foundation, scope_reader, provider


def test_scope_denial_happens_before_intake_or_d03_detail_reads():
    foundation = _Foundation(deny=True)
    host, context, request, guard, _, scope_reader, provider = _host(
        foundation=foundation,
    )

    with pytest.raises(AuthenticatedIntakeHostError, match="enqueue failed closed"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert guard.bound == [request]
    assert scope_reader.read == [(context, "SIG-1")]
    assert len(foundation.checked) == 1
    assert foundation.checked[0][1] == "tia.intake.task.enqueue"
    assert foundation.checked[0][2] == Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
    # Human request sessions are revalidated/bound, never revoked as cleanup.
    assert not hasattr(provider, "close_context")


def test_expired_or_revoked_request_is_rejected_by_foundation_guard_before_scope_lookup():
    context, request = _trusted_request()
    guard = _RequestGuard(context, fail=True)
    host, _, _, _, _, scope_reader, _ = _host(guard=guard)

    with pytest.raises(AuthenticatedIntakeHostError, match="enqueue failed closed"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert guard.bound == [request]
    assert scope_reader.read == []


def test_caller_cannot_supply_actor_or_scope_claims():
    fields = IntakeTaskSubmission.__dataclass_fields__
    assert set(fields) == {"signal_id", "request_id"}


def test_host_rejects_any_permission_other_than_dedicated_enqueue_permission():
    with pytest.raises(ValueError, match="dedicated TIA task-enqueue permission"):
        _host(permission="business:read")
