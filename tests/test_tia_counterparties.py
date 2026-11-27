"""Tests for the TIA external counterparty registry."""

import sqlite3
import unittest

from group_foundation.models import Scope
from tia.companies import (
    CounterpartyAlreadyExists,
    CounterpartyProfile,
    CounterpartyRole,
    CounterpartyStatus,
    SQLiteCounterpartyRepository,
)


def party(counterparty_id="CP-001", **overrides):
    values = dict(
        counterparty_id=counterparty_id,
        scope=Scope("GRP-001", business_id="BUS-TIA"),
        legal_name="  Pacific   Marine Oils S.A. ",
        country="Peru",
        roles=(CounterpartyRole.SUPPLIER, CounterpartyRole.MANUFACTURER),
        source_refs=("https://example.org/company-profile",),
        website_url="https://example.org",
    )
    values.update(overrides)
    return CounterpartyProfile(**values)


class CounterpartyProfileTests(unittest.TestCase):
    def test_name_is_normalized_for_exact_duplicate_detection(self):
        first = party()
        second = party(legal_name="PACIFIC MARINE OILS S.A.")
        self.assertEqual(first.normalized_name, second.normalized_name)

    def test_source_provenance_and_roles_are_required(self):
        with self.assertRaises(ValueError):
            party(source_refs=())
        with self.assertRaises(ValueError):
            party(roles=())

    def test_external_counterparty_requires_exact_business_scope(self):
        with self.assertRaises(ValueError):
            party(scope=Scope("GRP-001"))


class CounterpartyRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteCounterpartyRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_create_and_read_preserves_source_and_role_data(self):
        item = party()
        self.repository.create(item)
        self.assertEqual(
            self.repository.get("CP-001", business_id="BUS-TIA"),
            item,
        )

    def test_exact_duplicate_company_name_and_country_is_rejected(self):
        self.repository.create(party())
        with self.assertRaises(CounterpartyAlreadyExists):
            self.repository.create(party("CP-002", legal_name="PACIFIC MARINE OILS S.A."))

    def test_same_name_in_another_business_is_a_separate_record(self):
        first = party()
        second = party(
            "CP-002",
            scope=Scope("GRP-001", business_id="BUS-OTHER"),
        )
        self.repository.create(first)
        self.repository.create(second)
        self.assertEqual(len(self.repository.list_for_business("BUS-TIA")), 1)
        self.assertEqual(len(self.repository.list_for_business("BUS-OTHER")), 1)

    def test_cross_business_read_is_not_found(self):
        self.repository.create(party())
        from tia.companies import CounterpartyNotFound
        with self.assertRaises(CounterpartyNotFound):
            self.repository.get("CP-001", business_id="BUS-OTHER")

    def test_status_is_not_promoted_by_discovery(self):
        item = party()
        self.assertEqual(item.status, CounterpartyStatus.DISCOVERED)


if __name__ == "__main__":
    unittest.main()
