# Final Enterprise Department Acceptance — Owner-Directed Final Run

## Owner instruction
The full D01–D09 batch is also run automatically by CI on qualifying implementation PRs as a repeatable regression guard. Those CI runs are **not** the final Owner-directed acceptance. Execute the final acceptance once after all department work and open implementation PRs are merged and the final source review is complete.

## Single command
```bash
python -m tests.run_enterprise_department_acceptance
```

The runner is deliberately named `run_enterprise_department_acceptance.py`, not `test_*.py`; normal unittest discovery will not execute it accidentally. Importing the module also does not execute tests.

## Department coverage

| Department | Prepared acceptance modules |
|---|---|
| D01 Operations & Organizational Management | Baseline, catalogue, operations adapters/query, all-suite evaluation, integrated human/AI task cycle, creation/lifecycle/output/review, cross-department handoff, SLA |
| D02 Technology & AI Systems | Service activation, change/release approval and evidence, incidents, backup/restore, security remediation and SLO |
| D03 Research & Technology Intelligence | Source policy, project activation, evidence provenance, finding corroboration, reviewed/approved reports |
| D04 Learning, Development & Knowledge | Classified knowledge, Owner publication, human/AI learning paths, assessment attempts and independent verification |
| D05 Legal & Governance | Legal entity, contract review/approval/execution evidence, compliance obligations and scope |
| D06 Finance & Administration | Double-entry ledger, budget planning/variance, tax evidence, AP/AR invoices, posted journal linkage and settlements |
| D07 Strategy & Business Development | Strategy and business-development workflows |
| D08 Marketing & Communications | Marketing and communications workflows |
| D09 HR & Talent Management | Human talent registry, onboarding/offboarding, learning evidence and performance review |
| Shared enterprise foundations | Department catalogues/evaluation, task broker, identity, permissions, audit, architecture boundaries, Owner separation of duties and phase acceptance |

TIA-specific test modules are intentionally excluded while the Owner's TIA pause remains in force.

## Acceptance principles
- A Draft catalogue or test-only Approved snapshot is not production approval.
- A passing unit/integration test is not a production deployment or operational acceptance.
- Synthetic identities, grants, evidence, source adapters, tax engines, scanners, bank evidence and cloud providers must be reported as synthetic.
- No external email, marketplace listing, payment, contract signature, tax filing, cloud deployment, secret provisioning or production permission grant is performed by this test batch.
- Any failed test blocks acceptance; do not hide, skip or weaken a failed scenario to obtain a green result.
- If a defect is found, fix it, update the affected evidence and rerun the complete batch; do not run partial subsets or weaken scenarios. The Owner requested no repeated partial test runs.

## Final report output template

- Repository commit:
- GitHub Actions/run reference (if run in CI):
- Python version:
- Start/end timestamps:
- Total tests:
- Passed / failed / errors / skipped:
- D01 result and gaps:
- D02 result and gaps:
- D03 result and gaps:
- D04 result and gaps:
- D05 result and gaps:
- D06 result and gaps:
- D07 result and gaps:
- D08 result and gaps:
- D09 result and gaps:
- Shared security/identity/audit result:
- Synthetic adapters and integrations:
- Production integrations actually connected:
- Owner decisions still required:
- Final status: PASS / FAIL / NOT RUN

## Continuous CI regression evidence

The following complete-batch CI runs are regression evidence only; they do not replace the final Owner-directed run:

| Date | PR head | Workflow | Result |
|---|---|---|---|
| 30 Nov 2026 | PR #519 — `a1c321fb6e4d148f6c427a87b4494696694822c9` | Final Enterprise Batch Acceptance Tests | 654 passed; 0 failures; 0 errors; 0 skipped |

## Current status
**FINAL OWNER-DIRECTED ACCEPTANCE: NOT RUN.** The complete batch has passed in CI on current implementation PR heads, but open implementation work remains and the final source review is not complete.
