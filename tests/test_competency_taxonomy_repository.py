import sqlite3
import unittest

from group_operating_systems.workforce.competency_taxonomy import (
    CompetencyAlias, CompetencyDefinition, CompetencyTaxonomy, TaxonomyStatus,
)
from group_operating_systems.workforce.competency_taxonomy_repository import (
    CompetencyTaxonomyConflict, CompetencyTaxonomyNotApproved,
    SQLiteCompetencyTaxonomyRepository,
)


APPROVED_AT = "2026-12-01T10:00:00+00:00"


def approved_taxonomy(version="1.0.0"):
    definition = CompetencyDefinition(
        competency_id="competency.market_analysis",
        taxonomy_id="D09-COMPETENCIES", taxonomy_version=version,
        name="Market Analysis", family="commercial",
        definition="Analyze market structure and demand",
        evidence_criteria=("Current verified assessment",),
        owner_department_id="D09", status=TaxonomyStatus.APPROVED,
        approved_by="OWNER", approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/market-analysis",
    )
    alias = CompetencyAlias(
        alias_id=f"alias-{version}", taxonomy_id="D09-COMPETENCIES",
        taxonomy_version=version,
        canonical_competency_id="competency.market_analysis",
        source_system="company_role_package", source_value="market_analysis",
        status=TaxonomyStatus.APPROVED, approved_by="OWNER",
        approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/market-analysis-alias",
    )
    return CompetencyTaxonomy(
        taxonomy_id="D09-COMPETENCIES", version=version,
        owner_department_id="D09", definitions=(definition,), aliases=(alias,),
        status=TaxonomyStatus.APPROVED, approved_by="OWNER",
        approved_at=APPROVED_AT,
        approval_evidence_ref="evidence://d09/taxonomy/approval",
    )


class SQLiteCompetencyTaxonomyRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteCompetencyTaxonomyRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_approved_taxonomy_round_trips_and_resolves_exact_approved_alias(self):
        taxonomy = approved_taxonomy()
        self.repository.create(taxonomy)
        self.assertEqual(self.repository.get("D09-COMPETENCIES", "1.0.0"), taxonomy)
        latest = self.repository.get_latest_approved("D09-COMPETENCIES")
        self.assertEqual(latest, taxonomy)
        self.assertEqual(
            latest.resolve("market_analysis", source_system="company_role_package"),
            "competency.market_analysis",
        )

    def test_newer_draft_blocks_fallback_to_older_approved_version(self):
        self.repository.create(approved_taxonomy("1.0.0"))
        draft = CompetencyTaxonomy(
            taxonomy_id="D09-COMPETENCIES", version="1.1.0",
            owner_department_id="D09", definitions=(),
            status=TaxonomyStatus.DRAFT,
        )
        self.repository.create(draft)
        self.assertEqual(self.repository.get_latest("D09-COMPETENCIES"), draft)
        with self.assertRaises(CompetencyTaxonomyNotApproved):
            self.repository.get_latest_approved("D09-COMPETENCIES")

    def test_duplicate_taxonomy_version_is_immutable(self):
        taxonomy = approved_taxonomy()
        self.repository.create(taxonomy)
        with self.assertRaises(CompetencyTaxonomyConflict):
            self.repository.create(taxonomy)

    def test_unknown_taxonomy_fails_closed(self):
        with self.assertRaises(Exception):
            self.repository.get_latest_approved("UNKNOWN")


if __name__ == "__main__":
    unittest.main()
