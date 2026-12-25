"""Pure-domain tests for immutable supplier-offer revision lineage."""

import unittest
from dataclasses import replace
from decimal import Decimal

from group_foundation.models import Scope
from tia.offers import (
    Offer,
    OfferQualitySpec,
    OfferRevision,
    OfferRevisionChain,
    OfferRevisionKind,
    OfferStatus,
)


def scope(business_id: str = "BUS-TIA") -> Scope:
    return Scope("GRP-001", "CO-001", business_id)


def offer(
    *,
    version: int = 1,
    business_id: str = "BUS-TIA",
    offer_id: str = "OFF-001",
    source_reference: str = "EMAIL-001",
    source_evidence_ids: tuple[str, ...] = ("EV-001",),
    price: str = "1250.00",
) -> Offer:
    return Offer(
        offer_id=offer_id,
        request_id="REQ-001",
        counterparty_id="CP-001",
        scope=scope(business_id),
        source_reference=source_reference,
        quoted_at=f"2026-12-{20 + version:02d}T10:00:00Z",
        price_per_tonne=Decimal(price),
        currency="USD",
        quantity_min_tonnes=Decimal("500"),
        quantity_max_tonnes=Decimal("1000"),
        incoterm_code="CIF",
        delivery_port="Shanghai",
        quality_specs=(OfferQualitySpec("EPA+DHA", "25", "%"),),
        source_evidence_ids=source_evidence_ids,
        created_by="EMP-001",
        created_at="2026-12-20T10:01:00Z",
        valid_until="2026-12-31",
        version=version,
        status=OfferStatus.RECEIVED,
    )


def revision(
    *,
    number: int = 1,
    revision_id: str | None = None,
    previous_revision_id: str | None = None,
    supersedes_revision_id: str | None = None,
    snapshot: Offer | None = None,
    kind: OfferRevisionKind | None = None,
    business_id: str = "BUS-TIA",
) -> OfferRevision:
    actual_kind = kind or (
        OfferRevisionKind.INITIAL if number == 1 else OfferRevisionKind.SUPPLIER_REPLACEMENT
    )
    return OfferRevision(
        revision_id=revision_id or f"REV-{number:03d}",
        offer_id="OFF-001",
        revision_number=number,
        kind=actual_kind,
        scope=scope(business_id),
        request_id="REQ-001",
        counterparty_id="CP-001",
        snapshot=snapshot or offer(version=number, business_id=business_id),
        recorded_by="EMP-001",
        recorded_at=f"2026-12-{20 + number:02d}T10:05:00Z",
        previous_revision_id=previous_revision_id,
        supersedes_revision_id=supersedes_revision_id,
    )


class OfferRevisionModelTests(unittest.TestCase):
    def test_initial_revision_has_no_predecessor(self):
        item = revision()
        self.assertEqual(item.kind, OfferRevisionKind.INITIAL)
        self.assertIsNone(item.previous_revision_id)
        self.assertIsNone(item.supersedes_revision_id)
        self.assertEqual(item.snapshot.version, 1)

    def test_revision_recorded_at_requires_timezone(self):
        with self.assertRaisesRegex(ValueError, "must include a timezone"):
            replace(revision(), recorded_at="2026-12-25T10:00:00")

    def test_initial_revision_rejects_predecessor(self):
        with self.assertRaisesRegex(ValueError, "cannot have a predecessor"):
            revision(previous_revision_id="REV-000")

    def test_supplier_replacement_requires_explicit_predecessor(self):
        with self.assertRaisesRegex(ValueError, "previous_revision_id is required"):
            revision(number=2)

    def test_supplier_replacement_must_supersede_the_same_predecessor(self):
        with self.assertRaisesRegex(ValueError, "immediate predecessor"):
            revision(
                number=2,
                previous_revision_id="REV-001",
                supersedes_revision_id="REV-000",
            )

    def test_supplier_revision_number_is_independent_of_offer_record_version(self):
        item = revision(
            number=2,
            previous_revision_id="REV-001",
            supersedes_revision_id="REV-001",
            snapshot=offer(version=3),
        )
        self.assertEqual(item.revision_number, 2)
        self.assertEqual(item.offer_record_version, 3)

    def test_revision_snapshot_rejects_mutable_nested_collections(self):
        mutable_snapshot = replace(offer(), source_evidence_ids=["EV-001"])
        with self.assertRaisesRegex(ValueError, "immutable tuples"):
            revision(snapshot=mutable_snapshot)

    def test_revision_identity_and_scope_must_match_snapshot(self):
        with self.assertRaisesRegex(ValueError, "identity and exact scope"):
            revision(snapshot=offer(offer_id="OFF-OTHER"))

    def test_counter_offer_is_not_a_revision_kind(self):
        self.assertEqual(
            {item.value for item in OfferRevisionKind},
            {"initial", "supplier_replacement"},
        )


class OfferRevisionChainTests(unittest.TestCase):
    def test_chain_appends_immutable_supplier_replacements(self):
        first = revision()
        chain = OfferRevisionChain((first,))
        second_snapshot = offer(
            version=3,
            source_reference="EMAIL-MSG-002",
            source_evidence_ids=("EV-002", "EV-003"),
            price="1210.00",
        )
        second = revision(
            number=2,
            previous_revision_id=first.revision_id,
            supersedes_revision_id=first.revision_id,
            snapshot=second_snapshot,
        )
        updated = chain.append(second)

        self.assertEqual(chain.revisions, (first,))
        self.assertEqual(updated.revisions, (first, second))
        self.assertEqual(updated.latest_revision, second)
        self.assertEqual(updated.latest_revision.revision_number, 2)
        self.assertEqual(updated.latest_revision.offer_record_version, 3)
        self.assertTrue(updated.is_superseded("REV-001"))
        self.assertFalse(updated.is_superseded("REV-002"))
        self.assertEqual(updated.superseded_revision_ids, ("REV-001",))
        self.assertEqual(updated.latest_revision.snapshot.source_evidence_ids, ("EV-002", "EV-003"))
        self.assertEqual(first.snapshot.source_evidence_ids, ("EV-001",))

    def test_chain_requires_contiguous_revision_numbers(self):
        with self.assertRaisesRegex(ValueError, "contiguous"):
            OfferRevisionChain((revision(), revision(number=3,
                previous_revision_id="REV-001", supersedes_revision_id="REV-001")))

    def test_chain_rejects_branching_or_wrong_predecessor(self):
        with self.assertRaisesRegex(ValueError, "immediately previous"):
            OfferRevisionChain((
                revision(),
                revision(
                    number=2,
                    previous_revision_id="REV-999",
                    supersedes_revision_id="REV-999",
                ),
            ))

    def test_chain_rejects_duplicate_revision_ids(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            OfferRevisionChain((
                revision(revision_id="REV-001"),
                revision(number=2, revision_id="REV-002",
                         previous_revision_id="REV-001", supersedes_revision_id="REV-001"),
                revision(number=3, revision_id="REV-001",
                         previous_revision_id="REV-002", supersedes_revision_id="REV-002"),
            ))

    def test_chain_rejects_cross_business_identity(self):
        with self.assertRaisesRegex(ValueError, "identity and exact scope"):
            second_snapshot = offer(version=2, business_id="BUS-OTHER")
            second = revision(
                number=2,
                business_id="BUS-OTHER",
                previous_revision_id="REV-001",
                supersedes_revision_id="REV-001",
                snapshot=second_snapshot,
            )
            OfferRevisionChain((revision(), second))

    def test_chain_rejects_a_different_offer_identity(self):
        with self.assertRaisesRegex(ValueError, "identity and exact scope"):
            second_snapshot = offer(version=2, offer_id="OFF-OTHER")
            second = replace(
                revision(
                    number=2,
                    previous_revision_id="REV-001",
                    supersedes_revision_id="REV-001",
                ),
                offer_id="OFF-OTHER",
                snapshot=second_snapshot,
            )
            OfferRevisionChain((revision(), second))


if __name__ == "__main__":
    unittest.main()
