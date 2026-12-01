from __future__ import annotations

import unittest

from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyAlias,
    CompetencyDefinition,
    CompetencyTaxonomy,
    TaxonomyStatus,
)


class CompetencyTaxonomyContractTests(unittest.TestCase):
    def definition(self, *, status=TaxonomyStatus.DRAFT):
        approved = status == TaxonomyStatus.APPROVED
        return CompetencyDefinition(
            competency_id="D09.COMP.001",
            taxonomy_id="AI_GROUP_COMPETENCIES",
            taxonomy_version="1.0.0",
            name="Example competency",
            family="functional",
            definition="A test-only definition; not an enterprise competency seed.",
            evidence_criteria=("independently assessed work sample",),
            owner_department_id="D09",
            status=status,
            approved_by="D09_OWNER",
            approved_at="2026-12-01T00:00:00Z" if approved else None,
            approval_evidence_ref="evidence://taxonomy/approval/1" if approved else None,
        )

    def test_draft_taxonomy_never_resolves_ids(self):
        definition = self.definition()
        taxonomy = CompetencyTaxonomy(
            taxonomy_id="AI_GROUP_COMPETENCIES",
            version="1.0.0",
            owner_department_id="D09",
            definitions=(definition,),
        )
        self.assertIsNone(taxonomy.resolve("D09.COMP.001"))
        self.assertIsNone(taxonomy.resolve("legacy_free_text_id", source_system="company_factory"))

    def test_approved_taxonomy_requires_approval_evidence(self):
        definition = self.definition(status=TaxonomyStatus.APPROVED)
        with self.assertRaisesRegex(ValueError, "approver, timestamp and evidence"):
            CompetencyTaxonomy(
                taxonomy_id="AI_GROUP_COMPETENCIES",
                version="1.0.0",
                owner_department_id="D09",
                definitions=(definition,),
                status=TaxonomyStatus.APPROVED,
            )

    def test_approved_taxonomy_resolves_only_exact_canonical_ids(self):
        definition = self.definition(status=TaxonomyStatus.APPROVED)
        taxonomy = CompetencyTaxonomy(
            taxonomy_id="AI_GROUP_COMPETENCIES",
            version="1.0.0",
            owner_department_id="D09",
            definitions=(definition,),
            status=TaxonomyStatus.APPROVED,
            approved_by="OWNER",
            approved_at="2026-12-01T00:00:00Z",
            approval_evidence_ref="evidence://taxonomy/approval/1",
        )
        self.assertEqual(taxonomy.resolve("D09.COMP.001"), "D09.COMP.001")
        self.assertIsNone(taxonomy.resolve("business_operations"))

    def test_alias_requires_explicit_approval_and_source_system(self):
        definition = self.definition(status=TaxonomyStatus.APPROVED)
        alias = CompetencyAlias(
            alias_id="ALIAS-001",
            taxonomy_id="AI_GROUP_COMPETENCIES",
            taxonomy_version="1.0.0",
            canonical_competency_id="D09.COMP.001",
            source_system="company_factory",
            source_value="business_operations",
            status=TaxonomyStatus.APPROVED,
            approved_by="OWNER",
            approved_at="2026-12-01T00:00:00Z",
            approval_evidence_ref="evidence://taxonomy/alias/1",
        )
        taxonomy = CompetencyTaxonomy(
            taxonomy_id="AI_GROUP_COMPETENCIES",
            version="1.0.0",
            owner_department_id="D09",
            definitions=(definition,),
            aliases=(alias,),
            status=TaxonomyStatus.APPROVED,
            approved_by="OWNER",
            approved_at="2026-12-01T00:00:00Z",
            approval_evidence_ref="evidence://taxonomy/approval/1",
        )
        self.assertIsNone(taxonomy.resolve("business_operations"))
        self.assertEqual(
            taxonomy.resolve("business_operations", source_system="company_factory"),
            "D09.COMP.001",
        )
        self.assertIsNone(taxonomy.resolve("business_operations", source_system="other_system"))

    def test_alias_cannot_target_an_unknown_competency(self):
        alias = CompetencyAlias(
            alias_id="ALIAS-001",
            taxonomy_id="AI_GROUP_COMPETENCIES",
            taxonomy_version="1.0.0",
            canonical_competency_id="UNKNOWN",
            source_system="company_factory",
            source_value="business_operations",
        )
        with self.assertRaisesRegex(ValueError, "must target a competency"):
            CompetencyTaxonomy(
                taxonomy_id="AI_GROUP_COMPETENCIES",
                version="1.0.0",
                owner_department_id="D09",
                definitions=(self.definition(),),
                aliases=(alias,),
            )

    def test_duplicate_source_aliases_are_rejected(self):
        definition = self.definition(status=TaxonomyStatus.APPROVED)
        aliases = tuple(
            CompetencyAlias(
                alias_id=alias_id,
                taxonomy_id="AI_GROUP_COMPETENCIES",
                taxonomy_version="1.0.0",
                canonical_competency_id="D09.COMP.001",
                source_system="company_factory",
                source_value="business_operations",
                status=TaxonomyStatus.APPROVED,
                approved_by="OWNER",
                approved_at="2026-12-01T00:00:00Z",
                approval_evidence_ref=f"evidence://taxonomy/alias/{alias_id}",
            )
            for alias_id in ("ALIAS-001", "ALIAS-002")
        )
        with self.assertRaisesRegex(ValueError, "may map only once"):
            CompetencyTaxonomy(
                taxonomy_id="AI_GROUP_COMPETENCIES",
                version="1.0.0",
                owner_department_id="D09",
                definitions=(definition,),
                aliases=aliases,
            )

    def test_approval_evidence_must_be_timestamped_and_registered(self):
        with self.assertRaisesRegex(ValueError, "evidence://"):
            CompetencyDefinition(
                competency_id="D09.COMP.001",
                taxonomy_id="AI_GROUP_COMPETENCIES",
                taxonomy_version="1.0.0",
                name="Example",
                family="functional",
                definition="Test-only.",
                evidence_criteria=("independent work sample",),
                owner_department_id="D09",
                status=TaxonomyStatus.APPROVED,
                approved_by="OWNER",
                approved_at="2026-12-01T00:00:00Z",
                approval_evidence_ref="unregistered://approval",
            )

    def test_approved_taxonomy_rejects_unapproved_definitions(self):
        with self.assertRaisesRegex(ValueError, "all definitions to be approved"):
            CompetencyTaxonomy(
                taxonomy_id="AI_GROUP_COMPETENCIES",
                version="1.0.0",
                owner_department_id="D09",
                definitions=(self.definition(),),
                status=TaxonomyStatus.APPROVED,
                approved_by="OWNER",
                approved_at="2026-12-01T00:00:00Z",
                approval_evidence_ref="evidence://taxonomy/approval/1",
            )


if __name__ == "__main__":
    unittest.main()
