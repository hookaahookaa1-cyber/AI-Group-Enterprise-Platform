"""Tests for four independent evidence-backed Company readiness gates."""
import sqlite3
import unittest
from dataclasses import replace

from group_operating_systems.strategy.company_operating_plan import CompanyOperatingPlan, CompanyReadiness, ReadinessState
from group_operating_systems.strategy.company_readiness import (
    ReadinessDimension, ReadinessGateAssessment, CompanyReadinessAssessmentError,
    CompanyReadinessAssessmentConflict, SQLiteCompanyReadinessAssessmentRepository,
    build_company_readiness_assessment_set,
)


def plan():
    return CompanyOperatingPlan(
        plan_id="COP-1", blueprint_id="CBP-1", blueprint_version=1,
        provisioning_id="PRV-1", group_id="G-1", company_id="CO-1",
        business_id="BUS-1", business_name="Service Business",
        scope_mode="proposed_platform_company", functions=("Operations", "Finance"),
        workforce_role_packages=("Business Lead",), workflows=("Qualify",),
        systems=("CRM",), interfaces=("Internal workspace",),
        data_domains=("Customer",), integration_requirements=("API adapter",),
        risk_controls=("Least privilege",), central_shared_service_dependencies=("D01",),
        readiness=CompanyReadiness(), evidence_refs=("EV-1",), assumptions=(),
        unknowns=("Unit economics",), created_by="EMP-D07", created_at="now",
    )


def assessments():
    return (
        ReadinessGateAssessment(ReadinessDimension.DIGITAL, ReadinessState.READY,
                                ("digital.acceptance.v1",), ("EV-DIGITAL",), (),
                                "EMP-D02", "2026-11-30T12:00:00Z",
                                "EMP-D05", "2026-11-30T12:05:00Z", "APR-DIGITAL"),
        ReadinessGateAssessment(ReadinessDimension.OPERATIONAL, ReadinessState.IN_PROGRESS,
                                ("operations.acceptance.v1",), (), (),
                                "EMP-D01", "2026-11-30T12:00:00Z"),
        ReadinessGateAssessment(ReadinessDimension.COMMERCIAL, ReadinessState.BLOCKED,
                                ("commercial.acceptance.v1",), (), ("Unit economics unverified",),
                                "EMP-D07", "2026-11-30T12:00:00Z"),
        ReadinessGateAssessment(ReadinessDimension.LEGAL_REGULATORY, ReadinessState.NOT_ASSESSED,
                                (), (), (), "", ""),
    )


class CompanyReadinessAssessmentTests(unittest.TestCase):
    def test_preserves_four_independent_readiness_dimensions(self):
        record = build_company_readiness_assessment_set(
            plan(), assessments(), assessment_set_id="CRA-1", assessment_version=1,
            created_by="EMP-D07", created_at="now",
        )
        by_dimension = {item.dimension: item.state for item in record.assessments}
        self.assertEqual(by_dimension[ReadinessDimension.DIGITAL], ReadinessState.READY)
        self.assertEqual(by_dimension[ReadinessDimension.OPERATIONAL], ReadinessState.IN_PROGRESS)
        self.assertEqual(by_dimension[ReadinessDimension.COMMERCIAL], ReadinessState.BLOCKED)
        self.assertEqual(by_dimension[ReadinessDimension.LEGAL_REGULATORY], ReadinessState.NOT_ASSESSED)

    def test_ready_requires_evidence_and_owner_approval_not_independent_review(self):
        with self.assertRaises(ValueError):
            ReadinessGateAssessment(ReadinessDimension.DIGITAL, ReadinessState.READY,
                                    ("criteria",), (), (), "A", "time", "", "", "approval")
        with self.assertRaises(ValueError):
            ReadinessGateAssessment(ReadinessDimension.DIGITAL, ReadinessState.READY,
                                    ("criteria",), ("evidence",), (), "A", "time", "", "", "")
        ready = ReadinessGateAssessment(
            ReadinessDimension.DIGITAL, ReadinessState.READY,
            ("criteria",), ("evidence",), (), "A", "time", "A", "time", "owner-approval",
        )
        self.assertEqual(ReadinessState.READY, ready.state)

    def test_blocked_requires_blocker_and_not_assessed_cannot_hide_evidence(self):
        with self.assertRaises(ValueError):
            ReadinessGateAssessment(ReadinessDimension.DIGITAL, ReadinessState.BLOCKED,
                                    ("criteria",), (), (), "A", "time")
        with self.assertRaises(ValueError):
            ReadinessGateAssessment(ReadinessDimension.LEGAL_REGULATORY, ReadinessState.NOT_ASSESSED,
                                    (), ("evidence",), (), "", "")

    def test_requires_exactly_four_dimensions(self):
        with self.assertRaises(ValueError):
            build_company_readiness_assessment_set(
                plan(), assessments()[:3], assessment_set_id="CRA-X", assessment_version=1,
                created_by="EMP-D07", created_at="now",
            )

    def test_new_version_must_supersede_prior_snapshot(self):
        with self.assertRaises(ValueError):
            build_company_readiness_assessment_set(
                plan(), assessments(), assessment_set_id="CRA-2", assessment_version=2,
                created_by="EMP-D07", created_at="now",
            )

    def test_repository_requires_contiguous_versions_and_exact_supersession(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyReadinessAssessmentRepository(db)
            first = build_company_readiness_assessment_set(
                plan(), assessments(), assessment_set_id="CRA-V1", assessment_version=1,
                created_by="EMP-D07", created_at="now",
            )
            repo.create(first)
            skipped = replace(
                first, assessment_set_id="CRA-V3", assessment_version=3,
                supersedes_assessment_set_id="CRA-V1",
            )
            with self.assertRaises(CompanyReadinessAssessmentConflict):
                repo.create(skipped)
            wrong_parent = replace(
                first, assessment_set_id="CRA-V2", assessment_version=2,
                supersedes_assessment_set_id="CRA-NOT-LATEST",
            )
            with self.assertRaises(CompanyReadinessAssessmentConflict):
                repo.create(wrong_parent)
            second = replace(
                first, assessment_set_id="CRA-V2", assessment_version=2,
                supersedes_assessment_set_id="CRA-V1",
            )
            repo.create(second)
            self.assertEqual(repo.get_latest_for_operating_plan("COP-1"), second)
        finally:
            db.close()

    def test_repository_round_trip_and_append_only_versions(self):
        db = sqlite3.connect(":memory:")
        try:
            repo = SQLiteCompanyReadinessAssessmentRepository(db)
            record = build_company_readiness_assessment_set(
                plan(), assessments(), assessment_set_id="CRA-DB", assessment_version=1,
                created_by="EMP-D07", created_at="now",
            )
            repo.create(record)
            self.assertEqual(repo.get("CRA-DB"), record)
            self.assertEqual(repo.get_version("COP-1", 1), record)
            with self.assertRaises(CompanyReadinessAssessmentConflict):
                repo.create(replace(record, assessment_set_id="CRA-DUP"))
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
