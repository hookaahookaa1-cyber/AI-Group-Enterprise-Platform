"""Test-only choreography for the accepted W1 EC-02 denial-gap contract.

This module is deliberately self-contained. It does not import or wire any
production Foundation/Operations service and never claims durable storage.
"""
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from enum import Enum
import re
import unittest


class TestOnlyGapStatus(str, Enum):
    CONFLICT = "CONFLICT"
    UNVERIFIED_FAILURE_DOMAIN = "UNVERIFIED_FAILURE_DOMAIN"


@dataclass(frozen=True)
class TestOnlyGapRequest:
    source_event_id: str
    source_fingerprint: str
    source_family: str
    scope_kind: str
    group_id: str | None
    company_id: str | None
    business_id: str | None
    failure_code: str
    observed_at: datetime
    correlation_id: str
    scope_refs_from_trusted_context: bool = False


@dataclass(frozen=True)
class TestOnlyGapRecord:
    incident_id: str
    source_event_id: str
    source_fingerprint: str
    source_family: str
    scope_kind: str
    group_id: str | None
    company_id: str | None
    business_id: str | None
    failure_code: str
    observed_at: datetime
    correlation_id: str
    state: str = "OPEN"


@dataclass(frozen=True)
class TestOnlyGapReceipt:
    status: TestOnlyGapStatus
    source_event_id: str
    source_fingerprint: str
    incident_id: str | None
    scope_tuple: tuple[str, str | None, str | None, str | None]
    failure_domain_id: str
    durability_attestation: None = None


class TestOnlyDenialGapRegistry:
    """In-memory contract fake; its receipts are never durable acknowledgements."""

    SOURCE_FAMILIES = frozenset({"FND_003_011", "FND_028_029"})
    FAILURE_CODES = frozenset({
        "append_rejected",
        "ack_unknown",
        "receipt_mismatch",
        "content_conflict",
        "adapter_unavailable",
        "invalid_event_envelope",
    })
    FINGERPRINT = re.compile(r"[0-9a-f]{64}")

    def __init__(self):
        self._records: dict[str, TestOnlyGapRecord] = {}
        self._next_id = 1

    @staticmethod
    def _bounded_opaque(value: str | None) -> bool:
        return (
            isinstance(value, str)
            and 0 < len(value.encode("utf-8")) <= 128
        )

    @classmethod
    def _validate(cls, request: TestOnlyGapRequest) -> None:
        if not cls._bounded_opaque(request.source_event_id):
            raise ValueError("invalid source_event_id")
        if not isinstance(request.source_fingerprint, str) or not cls.FINGERPRINT.fullmatch(
            request.source_fingerprint
        ):
            raise ValueError("invalid source_fingerprint")
        if request.source_family not in cls.SOURCE_FAMILIES:
            raise ValueError("invalid source_family")
        if request.failure_code not in cls.FAILURE_CODES:
            raise ValueError("invalid failure_code")
        if not cls._bounded_opaque(request.correlation_id):
            raise ValueError("invalid correlation_id")
        if (
            not isinstance(request.observed_at, datetime)
            or request.observed_at.tzinfo is None
            or request.observed_at.utcoffset() != timezone.utc.utcoffset(request.observed_at)
        ):
            raise ValueError("observed_at must be aware UTC")

        ids = (request.group_id, request.company_id, request.business_id)
        if any(value is not None and not cls._bounded_opaque(value) for value in ids):
            raise ValueError("invalid scope reference")
        if request.scope_kind == "GROUP":
            valid_scope = bool(request.group_id) and request.company_id is None and request.business_id is None
        elif request.scope_kind == "COMPANY":
            valid_scope = bool(request.group_id) and bool(request.company_id) and request.business_id is None
        elif request.scope_kind == "BUSINESS":
            valid_scope = bool(request.group_id) and bool(request.company_id) and bool(request.business_id)
        elif request.scope_kind == "SYSTEM_UNRESOLVED_TARGET":
            valid_scope = (
                request.source_family == "FND_003_011"
                and request.business_id is None
                and (request.company_id is None or bool(request.group_id))
                and (
                    not (request.group_id or request.company_id)
                    or request.scope_refs_from_trusted_context is True
                )
            )
        else:
            valid_scope = False
        if not valid_scope:
            raise ValueError("scope tuple does not match scope_kind")

    @staticmethod
    def _scope_tuple(request: TestOnlyGapRequest):
        return (
            request.scope_kind,
            request.group_id,
            request.company_id,
            request.business_id,
        )

    @staticmethod
    def _conflict_tuple(request: TestOnlyGapRequest):
        return (
            request.source_fingerprint,
            request.source_family,
            TestOnlyDenialGapRegistry._scope_tuple(request),
            request.failure_code,
        )

    def create(self, request: TestOnlyGapRequest) -> TestOnlyGapReceipt:
        self._validate(request)
        existing = self._records.get(request.source_event_id)
        if existing is not None:
            same = (
                existing.source_fingerprint,
                existing.source_family,
                (existing.scope_kind, existing.group_id, existing.company_id, existing.business_id),
                existing.failure_code,
            ) == self._conflict_tuple(request)
            if not same:
                return TestOnlyGapReceipt(
                    TestOnlyGapStatus.CONFLICT,
                    request.source_event_id,
                    request.source_fingerprint,
                    existing.incident_id,
                    self._scope_tuple(request),
                    "TEST-UNVERIFIED",
                )
            return self._receipt(existing)

        record = TestOnlyGapRecord(
            incident_id=f"TEST-INCIDENT-{self._next_id:04d}",
            source_event_id=request.source_event_id,
            source_fingerprint=request.source_fingerprint,
            source_family=request.source_family,
            scope_kind=request.scope_kind,
            group_id=request.group_id,
            company_id=request.company_id,
            business_id=request.business_id,
            failure_code=request.failure_code,
            observed_at=request.observed_at,
            correlation_id=request.correlation_id,
        )
        self._next_id += 1
        self._records[request.source_event_id] = record
        return self._receipt(record)

    @staticmethod
    def _receipt(record: TestOnlyGapRecord) -> TestOnlyGapReceipt:
        return TestOnlyGapReceipt(
            TestOnlyGapStatus.UNVERIFIED_FAILURE_DOMAIN,
            record.source_event_id,
            record.source_fingerprint,
            record.incident_id,
            (record.scope_kind, record.group_id, record.company_id, record.business_id),
            "TEST-UNVERIFIED",
        )

    def get(self, source_event_id: str) -> TestOnlyGapRecord | None:
        return self._records.get(source_event_id)


class DenialGapContractTests(unittest.TestCase):
    def request(self, **overrides):
        values = {
            "source_event_id": "scope-authz-denied:" + "a" * 32,
            "source_fingerprint": "b" * 64,
            "source_family": "FND_028_029",
            "scope_kind": "BUSINESS",
            "group_id": "GRP-1",
            "company_id": "CO-1",
            "business_id": "BUS-1",
            "failure_code": "ack_unknown",
            "observed_at": datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc),
            "correlation_id": "corr-1",
        }
        values.update(overrides)
        return TestOnlyGapRequest(**values)

    def test_exact_replay_is_idempotent_and_returns_same_record(self):
        registry = TestOnlyDenialGapRegistry()
        first = registry.create(self.request())
        replay = registry.create(self.request(observed_at=datetime(2026, 12, 17, 12, 1, tzinfo=timezone.utc)))

        self.assertEqual(first.incident_id, replay.incident_id)
        self.assertEqual(len(registry._records), 1)
        self.assertEqual(registry.get(first.source_event_id).state, "OPEN")

    def test_same_source_id_with_changed_fingerprint_is_conflict_without_overwrite(self):
        registry = TestOnlyDenialGapRegistry()
        first = registry.create(self.request())
        conflict = registry.create(self.request(source_fingerprint="c" * 64))

        self.assertEqual(conflict.status, TestOnlyGapStatus.CONFLICT)
        self.assertEqual(registry.get(first.source_event_id).source_fingerprint, "b" * 64)

    def test_same_source_id_with_changed_scope_or_failure_code_is_conflict(self):
        registry = TestOnlyDenialGapRegistry()
        first = registry.create(self.request())
        wrong_scope = registry.create(self.request(business_id="BUS-OTHER"))
        wrong_failure = registry.create(self.request(failure_code="append_rejected"))
        wrong_family = registry.create(self.request(source_family="FND_003_011"))

        self.assertEqual(wrong_scope.status, TestOnlyGapStatus.CONFLICT)
        self.assertEqual(wrong_failure.status, TestOnlyGapStatus.CONFLICT)
        self.assertEqual(wrong_family.status, TestOnlyGapStatus.CONFLICT)
        self.assertEqual(registry.get(first.source_event_id).business_id, "BUS-1")

    def test_scope_tuple_rules_cover_group_company_business_and_unresolved_target(self):
        cases = (
            self.request(scope_kind="GROUP", group_id="GRP-1", company_id=None, business_id=None),
            self.request(scope_kind="COMPANY", group_id="GRP-1", company_id="CO-1", business_id=None),
            self.request(scope_kind="BUSINESS"),
            self.request(
                source_family="FND_003_011",
                scope_kind="SYSTEM_UNRESOLVED_TARGET",
                group_id=None,
                company_id=None,
                business_id=None,
            ),
            self.request(
                source_family="FND_003_011",
                scope_kind="SYSTEM_UNRESOLVED_TARGET",
                group_id="GRP-PROVEN",
                company_id="CO-PROVEN",
                business_id=None,
                scope_refs_from_trusted_context=True,
            ),
        )
        for request in cases:
            with self.subTest(scope=request.scope_kind, ids=(request.group_id, request.company_id, request.business_id)):
                TestOnlyDenialGapRegistry._validate(request)

    def test_unresolved_target_rejects_unproven_parent_scope_and_non_fnd003_family(self):
        invalid = (
            self.request(
                source_family="FND_003_011",
                scope_kind="SYSTEM_UNRESOLVED_TARGET",
                group_id="GRP-GUESSED",
                company_id=None,
                business_id=None,
            ),
            self.request(
                source_family="FND_028_029",
                scope_kind="SYSTEM_UNRESOLVED_TARGET",
                group_id=None,
                company_id=None,
                business_id=None,
            ),
        )
        for request in invalid:
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    TestOnlyDenialGapRegistry._validate(request)

    def test_invalid_scope_tuples_are_rejected(self):
        invalid = (
            self.request(scope_kind="GROUP", group_id=None, company_id=None, business_id=None),
            self.request(scope_kind="COMPANY", group_id=None, company_id="CO-1", business_id=None),
            self.request(scope_kind="BUSINESS", business_id=None),
            self.request(scope_kind="SYSTEM_UNRESOLVED_TARGET", business_id="BUS-1"),
        )
        for request in invalid:
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    TestOnlyDenialGapRegistry._validate(request)

    def test_closed_vocabularies_fingerprint_and_utc_are_enforced(self):
        invalid = (
            self.request(source_family="FND_999"),
            self.request(failure_code="free-form-error"),
            self.request(source_fingerprint="B" * 64),
            self.request(observed_at=datetime(2026, 12, 17, 12, 0)),
        )
        for request in invalid:
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    TestOnlyDenialGapRegistry._validate(request)

    def test_record_contains_only_the_approved_minimized_fields(self):
        allowed = {
            "incident_id", "source_event_id", "source_fingerprint", "source_family",
            "scope_kind", "group_id", "company_id", "business_id", "failure_code",
            "observed_at", "correlation_id", "state",
        }
        self.assertEqual({item.name for item in fields(TestOnlyGapRecord)}, allowed)
        self.assertNotIn("actor_id", allowed)
        self.assertNotIn("permission", allowed)
        self.assertNotIn("exception", allowed)
        self.assertNotIn("payload", allowed)

    def test_test_fake_never_claims_durable_failure_domain(self):
        registry = TestOnlyDenialGapRegistry()
        receipt = registry.create(self.request())

        self.assertEqual(receipt.status, TestOnlyGapStatus.UNVERIFIED_FAILURE_DOMAIN)
        self.assertEqual(receipt.failure_domain_id, "TEST-UNVERIFIED")
        self.assertIsNone(receipt.durability_attestation)

    def test_fnd003_unresolved_target_never_invents_business_identity(self):
        registry = TestOnlyDenialGapRegistry()
        receipt = registry.create(self.request(
            source_family="FND_003_011",
            scope_kind="SYSTEM_UNRESOLVED_TARGET",
            group_id=None,
            company_id=None,
            business_id=None,
        ))

        self.assertEqual(receipt.scope_tuple, ("SYSTEM_UNRESOLVED_TARGET", None, None, None))
        self.assertIsNone(registry.get(receipt.source_event_id).business_id)


if __name__ == "__main__":
    unittest.main()
