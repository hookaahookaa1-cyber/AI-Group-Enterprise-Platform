from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest

from tia.agents.authenticated_intake_task_host import (
    AuthenticatedIntakeHostError,
    AuthenticatedIntakeTaskHost,
    IntakeTaskSubmission,
)
from tia.agents.postgres_task_provenance import PostgreSQLD03TaskProvenanceComposition


@dataclass
class _Context:
    actor_ref: str
    scope: object
    expires_at: datetime


class _ContextProvider:
    def __init__(self, context):
        self.context = context
        self.closed = []

    def resolve_current_context(self):
        return self.context

    def close_context(self, context):
        self.closed.append(context)


class _Noop:
    def load_signal(self, *_args):
        raise AssertionError("signal read must not run for invalid actor")

    def load_payload_field_mappings(self, *_args):
        raise AssertionError("mapping read must not run for invalid actor")

    def load_provenance_packet(self, *_args):
        raise AssertionError("D03 read must not run for invalid actor")

    def load_current_approved_sources(self, *_args):
        raise AssertionError("source read must not run for invalid actor")

    def verify_evidence_readback(self, *_args):
        raise AssertionError("evidence read must not run for invalid actor")

    def build_task(self, *_args):
        raise AssertionError("task build must not run for invalid actor")


def test_authenticated_intake_host_revokes_context_after_fail_closed_validation():
    context = _Context(
        actor_ref="",
        scope=None,
        expires_at=datetime.now(timezone.utc),
    )
    provider = _ContextProvider(context)
    # The host validates the concrete composition type at construction. This
    # test exits before any composition method can be reached.
    composition = object.__new__(PostgreSQLD03TaskProvenanceComposition)
    host = AuthenticatedIntakeTaskHost(
        context_provider=provider,
        intake_reader=_Noop(),
        d03_reader=_Noop(),
        task_factory=_Noop(),
        task_composition=composition,
        clock=lambda: datetime.now(timezone.utc),
    )

    with pytest.raises(AuthenticatedIntakeHostError, match="authenticated actor"):
        host.enqueue(IntakeTaskSubmission(signal_id="SIG-1", request_id="REQ-1"))

    assert provider.closed == [context]
