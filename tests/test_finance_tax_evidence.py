"""Batch acceptance cases for jurisdiction-scoped tax evidence; no tax advice."""
import sqlite3
import unittest
from dataclasses import replace
from group_foundation.models import Scope
from group_operating_systems.finance.tax import TaxRuleEvidence, TaxRuleStatus
from group_operating_systems.finance.tax_repository import SQLiteTaxEvidenceRepository, TaxEvidenceConflict


class TaxEvidenceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.repo=SQLiteTaxEvidenceRepository(self.db)
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.record=TaxRuleEvidence(
            "TAX-EVD-001",self.scope,"EG","LEGAL-ENTITY-UNCONFIRMED",
            "TAX-REG-UNCONFIRMED","commercial_trading","VAT","2026",
            "Official provision ref",(("standard_rate","source-extracted-not-populated"),),
            "https://official.example.invalid/tax","Official tax authority",
            "2026-01-01","2026-11-28T10:00:00Z","2026-01-01",None,
            "EMP-003","2026-11-28T10:00:00Z")

    def tearDown(self): self.db.close()

    def test_tax_rule_requires_exact_jurisdiction_entity_and_period(self):
        self.repo.create(self.record)
        self.assertEqual(self.repo.get(self.record.rule_id),self.record)
        self.assertEqual(self.repo.list_for_scope(self.scope,jurisdiction_code="EG",
            legal_entity_ref="LEGAL-ENTITY-UNCONFIRMED",tax_period="2026"),(self.record,))

    def test_activation_requires_independent_review(self):
        with self.assertRaisesRegex(ValueError,"reviewer and timestamp"):
            replace(self.record,status=TaxRuleStatus.ACTIVE)

    def test_active_rule_requires_dated_official_source(self):
        reviewed=replace(self.record,status=TaxRuleStatus.REVIEWED,
            reviewed_by="EMP-ACCOUNTANT",reviewed_at="2026-11-29T10:00:00Z",version=2)
        with self.assertRaisesRegex(ValueError,"dated official source"):
            replace(reviewed,status=TaxRuleStatus.ACTIVE,source_published_at=None,
                approval_ref="APR-OWNER",version=3)

    def test_tax_provenance_and_entity_scope_cannot_be_mutated(self):
        self.repo.create(self.record)
        altered=replace(self.record,legal_entity_ref="DIFFERENT-ENTITY",version=2)
        with self.assertRaises(TaxEvidenceConflict):
            self.repo.save(altered,expected_version=1)


if __name__=="__main__":
    unittest.main()
