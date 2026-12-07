"""Complete D01-D09 regression and final acceptance runner.

This file intentionally does not execute tests on import. CI may run the full
batch on implementation PRs as a regression guard. The final Owner-directed
acceptance run is performed once after all department work and PRs are merged:
    python -m tests.run_enterprise_department_acceptance

TIA tests are deliberately excluded while the Owner pause remains active.
"""
from __future__ import annotations
import sys
import unittest

DEPARTMENT_TEST_MODULES = (
    # D01 — Operations & Organizational Management
    "tests.test_organization_baseline",
    "tests.test_operations_department_catalog",
    "tests.test_operations_tool_adapters",
    "tests.test_group_tool_audit_reader",
    "tests.test_group_tool_audit_chain",
    "tests.test_group_tool_audit_anchor",
    "tests.test_group_tool_audit_witness",
    "tests.test_operations_query_service",
    "tests.test_d01_all_suite_evaluation_acceptance",
    "tests.test_d01_integrated_task_cycle",
    "tests.test_task_creation_application_service",
    "tests.test_task_lifecycle_application_service",
    "tests.test_task_output_application_service",
    "tests.test_task_review_workflow",
    "tests.test_task_handoff_workflow",
    "tests.test_task_sla_workflows",
    "tests.test_sla_scan_schedule_acceptance",
    "tests.test_sla_schedule_control_authorization",
    "tests.test_foundation_sla_schedule_control_integration",
    "tests.test_sla_scan_escalation_consumer",
    "tests.test_sla_review_case_workflow",
    "tests.test_sla_review_operational_reporting",
    "tests.test_sla_clock_pause_resume",
    "tests.test_sla_breach_incident_linkage",
    "tests.test_sla_incident_outbox_worker",
    "tests.test_sla_dead_letter_governance",
    "tests.test_internal_notification_inbox_and_incident_workflow",
    "tests.test_foundation_gated_workforce_assignment",
    "tests.test_platform_worker",
    "tests.test_platform_runtime",
    "tests.test_platform_probes",
    "tests.test_platform_scheduler_probe",
    "tests.test_platform_health",
    # D02 — Technology & AI Systems
    "tests.test_technology_operations_workflows",
    # D03 — AI Research & Technology Intelligence
    "tests.test_research_intelligence_workflows",
    "tests.test_research_jurisdiction_context",
    # D04 — Learning, Development & Knowledge
    "tests.test_group_knowledge",
    "tests.test_knowledge_learning_management",
    # D05 — Legal & Governance
    "tests.test_legal_governance_workflows",
    # D06 — Finance & Administration
    "tests.test_finance_budget_planning",
    "tests.test_venture_financial_model",
    "tests.test_finance_budget_service",
    "tests.test_finance_double_entry_ledger",
    "tests.test_finance_double_entry_ledger_repository_migrations",
    "tests.test_finance_tax_evidence",
    "tests.test_finance_invoice_lifecycle",
    "tests.test_group_finance_controls",
    # D07 — Strategy & Business Development
    "tests.test_strategy_business_development_workflows",
    "tests.test_strategy_venture_intake",
    "tests.test_strategy_venture_classification",
    "tests.test_strategy_company_blueprint",
    "tests.test_api_company_blueprints",
    "tests.test_strategy_company_provisioning",
    "tests.test_strategy_company_operating_plan",
    "tests.test_strategy_company_role_packages",
    "tests.test_strategy_company_workflow_specs",
    "tests.test_strategy_company_environment_plan",
    "tests.test_strategy_company_readiness",
    "tests.test_strategy_company_factory_preflight",
    "tests.test_strategy_company_factory_lifecycle",
    "tests.test_strategy_company_factory_owner_decision",
    "tests.test_strategy_company_factory_workforce_preparation",
    "tests.test_venture_intake_creator_governance",
    "tests.test_strategy_venture_evaluation",
    "tests.test_strategy_venture_task_draft_preview",
    "tests.test_strategy_venture_task_catalog_readiness",
    "tests.test_venture_task_package_binding",
    "tests.test_venture_task_binding_application",
    "tests.test_venture_approved_draft_task_creation",
    "tests.test_api_venture_draft_tasks",
    "tests.test_api_venture_task_bindings",
    "tests.test_strategy_venture_evaluation_persistence",
    "tests.test_strategy_venture_evaluation_report",
    "tests.test_venture_owner_decision",
    # D08 — Marketing & Communications
    "tests.test_marketing_communications_workflows",
    # D09 — HR & Talent Management
    "tests.test_human_talent_registry",
    "tests.test_agent_capability_registry",
    "tests.test_competency_taxonomy_repository",
    "tests.test_competency_taxonomy_repository_migrations",
    "tests.test_proficiency_scale",
    "tests.test_hr_lifecycle_workflows",
    "tests.test_foundation_workforce_separation_of_duties",
    "tests.test_foundation_sod_policy_registry",
    "tests.test_foundation_sod_sqlite_integration",
    "tests.test_company_factory_foundation_candidate_verification",
    "tests.test_company_factory_workforce_fit_assessment",
    "tests.test_company_factory_d09_assessment_service",
    "tests.test_company_factory_d09_freshness_verifier",
    "tests.test_company_factory_d09_full_e2e",
    "tests.test_evidence_registry",
    # Shared enterprise acceptance, identity, audit, security and boundaries
    "tests.test_department_capability_catalog",
    "tests.test_department_evaluation_runner",
    "tests.test_group_operating_systems_architecture",
    "tests.test_group_operating_systems_integration",
    "tests.test_group_operational_reports",
    "tests.test_group_task_performance",
    "tests.test_group_tool_broker",
    "tests.test_model_registry",
    "tests.test_authorized_model_configuration",
    "tests.test_model_catalog",
    "tests.test_authorized_model_catalog",
    "tests.test_model_evaluation_store",
    "tests.test_model_research_sources",
    "tests.test_platform_unit_of_work",
    "tests.test_platform_schema_migrations",
    "tests.test_platform_events",
    "tests.test_repository_concurrency_conformance",
    "tests.test_owner_separation_of_duties",
    "tests.test_api_venture_intake",
    "tests.test_api_venture_evaluation",
    "tests.test_access_control_module_boundary",
    "tests.test_architecture_boundaries",
    "tests.test_approval_workflow",
    "tests.test_foundation_usage_overrun_workflow",
    "tests.test_catalog_approval_policy",
    "tests.test_catalog_approval_application",
    "tests.test_catalog_approval_application_service",
    "tests.test_audit_history",
    "tests.test_foundation",
    "tests.test_cloud_run_workload_credential_contract",
    "tests.test_workload_credential_key_lifecycle_contract",
    "tests.test_jurisdiction_context",
    "tests.test_phase1_acceptance_scenario",
    "tests.test_phase1_end_to_end_trace",
    "tests.test_phase1_trusted_operational_scenario",
)


def build_suite() -> unittest.TestSuite:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for module_name in DEPARTMENT_TEST_MODULES:
        suite.addTests(loader.loadTestsFromName(module_name))
    return suite


def main() -> int:
    print("TIA tests are excluded. This batch validates D01-D09 and shared enterprise foundations.")
    print(f"Acceptance modules: {len(DEPARTMENT_TEST_MODULES)}")
    result = unittest.TextTestRunner(verbosity=2).run(build_suite())
    print(
        "FINAL ENTERPRISE ACCEPTANCE: "
        + ("PASS" if result.wasSuccessful() else "FAIL")
        + f" | tests={result.testsRun} | failures={len(result.failures)}"
        + f" | errors={len(result.errors)} | skipped={len(result.skipped)}"
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
