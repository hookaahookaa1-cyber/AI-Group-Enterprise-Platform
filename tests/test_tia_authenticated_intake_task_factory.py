"""Tests for the configurable authenticated TIA Intake task factory."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.model_routing import DataClassification
from tia.agents.authenticated_intake_task_factory import (
    AuthenticatedIntakeAgentTaskFactory,
    AuthenticatedIntakeTaskFactoryError,
)
from tia.intake.models import (
    HypothesisKind, IntakeOriginKind, IntakeSignalKind, IntakeSignalStatus,
    SignalHypothesis, TIAIntakeSignal,
)


class AuthenticatedIntakeTaskFactoryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
        self.scope = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="PRINCIPAL-1",
                employee_id="EMPLOYEE-1",
                issuer="foundation",
                subject="employee:EMPLOYEE-1",
            ),
            authenticated_at="2026-12-24T11:00:00+00:00",
            authentication_method="foundation-test",
            expires_at=1_800_000_000,
            session_id="s" * 32,
        )
        self.signal = TIAIntakeSignal(
            signal_id="SIG-FACTORY-1",
            scope=self.scope,
            kind=IntakeSignalKind.CAPABILITY,
            origin_kind=IntakeOriginKind.INTERNAL_RESEARCH,
            origin_reference="internal://research/1",
            title="Fish oil sourcing capability",
            statement="Identify verifiable supplier capability.",
            captured_by="EMPLOYEE-1",
            captured_at="2026-12-24T11:00:00+00:00",
            hypotheses=(SignalHypothesis(
                "HYP-1", HypothesisKind.OTHER,
                "Find verified suppliers.",
            ),),
            status=IntakeSignalStatus.RESEARCH,
        )

    def _factory(self, *, payload_builder=None, **changes):
        values = {
            "role_id": "tia.agent.discovery",
            "input_contract": "DiscoveryProfile",
            "expected_output_contract": "SourcedCandidateSet",
            "payload_builder": payload_builder or (
                lambda _context, signal, request_id: {
                    "product": signal.title,
                    "request_id": request_id,
                }
            ),
            "requested_capabilities": ("approved_source.search",),
            "attempt_limit": 3,
            "deadline_ttl": timedelta(minutes=5),
            "clock": lambda: self.now,
            "correlation_id_factory": lambda: "corr-intake-factory-1",
        }
        values.update(changes)
        return AuthenticatedIntakeAgentTaskFactory(**values)

    def test_builds_valid_deterministic_task_from_trusted_persisted_signal(self):
        factory = self._factory()
        first = factory.build_task(self.context, self.signal, "REQ-1")
        second = factory.build_task(self.context, self.signal, "REQ-1")

        self.assertIsInstance(first, AgentTaskEnvelope)
        self.assertEqual(first.task_id, second.task_id)
        self.assertEqual(first.idempotency_key, second.idempotency_key)
        self.assertEqual(first.role_id, "tia.agent.discovery")
        self.assertEqual(first.scope, self.scope)
        self.assertEqual(first.request_id, "REQ-1")
        self.assertEqual(first.input_payload, {
            "product": self.signal.title, "request_id": "REQ-1",
        })
        self.assertEqual(first.deadline_at, self.now + timedelta(minutes=5))
        self.assertEqual(first.data_classification, DataClassification.BUSINESS_CONFIDENTIAL)

    def test_signal_version_change_changes_idempotency_identity(self):
        factory = self._factory()
        first = factory.build_task(self.context, self.signal, "REQ-1")
        revised = replace(self.signal, version=2)
        second = factory.build_task(self.context, revised, "REQ-1")
        self.assertNotEqual(first.task_id, second.task_id)
        self.assertNotEqual(first.idempotency_key, second.idempotency_key)

    def test_rejects_non_trusted_context_and_missing_employee_identity(self):
        with self.assertRaises(AuthenticatedIntakeTaskFactoryError):
            self._factory().build_task(object(), self.signal, "REQ-1")
        context_without_employee = replace(
            self.context,
            principal=replace(self.context.principal, employee_id=None),
        )
        with self.assertRaises(AuthenticatedIntakeTaskFactoryError):
            self._factory().build_task(context_without_employee, self.signal, "REQ-1")

    def test_rejects_signals_not_ready_for_research(self):
        signal = replace(self.signal, status=IntakeSignalStatus.TRIAGE)
        with self.assertRaisesRegex(AuthenticatedIntakeTaskFactoryError, "not ready"):
            self._factory().build_task(self.context, signal, "REQ-1")

    def test_rejects_missing_company_scope(self):
        signal = replace(self.signal, scope=Scope("GROUP-1", business_id="BUSINESS-1"))
        with self.assertRaisesRegex(AuthenticatedIntakeTaskFactoryError, "exact Group/Company/Business"):
            self._factory().build_task(self.context, signal, "REQ-1")

    def test_sanitizes_payload_builder_and_json_serialization_failures(self):
        factory = self._factory(payload_builder=lambda *_args: object())
        with self.assertRaisesRegex(AuthenticatedIntakeTaskFactoryError, "payload or correlation"):
            factory.build_task(self.context, self.signal, "REQ-1")

        def secret_failure(*_args):
            raise RuntimeError("sensitive provider response")

        factory = self._factory(payload_builder=secret_failure)
        with self.assertRaises(AuthenticatedIntakeTaskFactoryError) as raised:
            factory.build_task(self.context, self.signal, "REQ-1")
        self.assertNotIn("sensitive provider response", str(raised.exception))

    def test_rejects_unknown_role_contract_without_leaking_contract_errors(self):
        factory = self._factory(input_contract="UnknownContract")
        with self.assertRaisesRegex(AuthenticatedIntakeTaskFactoryError, "role contract"):
            factory.build_task(self.context, self.signal, "REQ-1")

    def test_requires_bounded_attempts_and_positive_deadline(self):
        with self.assertRaises(ValueError):
            self._factory(attempt_limit=0)
        with self.assertRaises(ValueError):
            self._factory(deadline_ttl=timedelta(0))


if __name__ == "__main__":
    unittest.main()
