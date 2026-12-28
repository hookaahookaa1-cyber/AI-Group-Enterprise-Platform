# DEC-AUTH-005 — Owner-Only Human Authority; No Mandatory Independent Human Reviewer

**Decision date:** 28 December 2026  
**Status:** APPROVED — explicit Owner direction in the AI Group / TIA project conversation  
**Authority:** Owner / Chairman — sole current human authority  
**Scope:** Entire AI Group Enterprise Platform, every Company and Business, all nine central departments D01–D09, TIA, Foundation, shared engines, governance, architecture, product, software delivery, evidence, security, operations and future project conversations  
**Supersedes:** Any prior internal project rule, specification, workflow or recommendation that makes a separate independent human reviewer, reviewer committee or second human approval a mandatory prerequisite to routine project execution or Owner decision.

## 1. Binding decision

The Owner is the sole human authority and final human decision-maker for the project. **No separate independent human reviewer, independent reviewer identity, reviewer committee, or second human approval is a mandatory project-wide prerequisite** for analysis, internal decisions, implementation, testing, evidence evaluation, routine governance or an Owner-reserved decision.

The project must not wait for a human role-holder who does not exist. The current assistant performs the integrated functional work across the nine departments under the existing Owner delegation. It may prepare, analyze, challenge, test, verify and recommend. The Owner retains final authority over reserved decisions and may accept a disclosed risk contrary to the assistant's recommendation.

This decision applies across AI Group and TIA, not merely to search providers or one approval workflow.

## 2. Replacement control model

Replace mandatory independent-human-review gates with the following:

1. **Assistant-led cross-functional assessment:** analyze the relevant legal, commercial, financial, operational, security, architecture, data, product and quality perspectives as applicable; identify assumptions, conflicts, uncertainty and consequences.
2. **Evidence-backed verification:** preserve exact source references, provenance, timestamps, scope, versions, digests, freshness, limitations and confidence. Do not promote an AI inference or a weak source into verified fact.
3. **Automated quality controls:** use tests, static analysis, schema/contract checks, CI, adversarial cases, persistence/concurrency/failure tests, audit readback and operational telemetry where relevant.
4. **Owner decision:** where a decision is Owner-reserved, present the exact decision, scope, evidence, material risks and recommendation to the Owner. The Owner's authenticated decision is the final human approval.
5. **Traceable execution:** record the real acting principal, decision-maker, decision, rationale, time, exact scope, evidence and subsequent execution result. Never invent a reviewer, signature, identity, qualification or approval event.

A functional review or internal challenge may still be recorded when useful. It is optional and is not represented as independent assurance. Existing reviewer fields may remain for compatibility or historical records, but absence of a reviewer must not block a decision governed by this policy.

## 3. Authority and safeguards that remain

This decision removes only the mandatory independent-human-review prerequisite. It does **not**:

- transfer or expand the Owner's authority, or authorize the assistant to perform Owner-reserved external, financial, legal, contractual, provider-activation or production acts;
- waive authentication, exact scope, least privilege, tenant/company/business isolation, permission checks, auditability, idempotency, immutable decision/evidence bindings or revocation;
- turn tests, an assistant analysis or a decision draft into Owner approval;
- authorize paid services, subscriptions, spending, auto-recharge, credentials, provider accounts, external data transfer, supplier communication, target-site retrieval or deployment;
- authorize disclosure of confidential or mixed commercial data to a search/model provider. Existing PUBLIC-only classification, exact query/payload authorization and provider-specific usage controls remain;
- turn search leads, AI inferences, catalogues or snippets into verified suppliers, current stock, binding offers or commercial truth;
- waive applicable law, statutory filing/signature rules, licensing, professional qualifications, contractual requirements, safety duties or regulator-mandated controls.

Where applicable law, a binding contract, provider terms or a regulator specifically requires a licensed professional, statutory signatory, certified assessor or other legally qualified person, that is a **narrow action-specific legal qualification requirement**, not a general project independent-review stage. Identify the exact requirement and hold only the affected legal act; continue unrelated safe work. Do not invent a qualified person or represent the assistant as licensed.

## 4. Interpretation of organizational and workflow roles

- Department, CEO, Director, reviewer, assessor and quality functions are functional responsibilities, not proof of separately staffed human roles.
- The assistant may perform routine internal functional assessment under DEC-AUTH-004. Its challenge is internal quality work, not independent assurance.
- An optional review record identifies the actual actor who performed that review; it cannot claim independence unless a genuinely separate authorized actor actually exists and the Owner explicitly requests that arrangement.
- Owner approval may follow a submitted request directly. A legacy `independent_review_required` flag is non-authoritative compatibility metadata and must not reinstate a mandatory reviewer gate.
- Repository branch protection and required automated checks remain binding. No agent may bypass them, fabricate a GitHub review or self-approve a protected PR. If repository configuration requires a human code review, that is a repository-level protection setting to be handled through its authorized administrative process, not by pretending a reviewer exists.

## 5. Application to the whole project

This decision governs, among other things:
- Foundation approvals, governance decisions, permission and authority rules, paid-usage and usage-overrun approvals, workforce/Company Factory decisions and separation-of-duties policy approval;
- TIA research disclosure, provider routing/failover, D03 source-policy decision records, source/evidence/claim workflows, trade analysis and product decisions;
- knowledge, tax, finance, legal, risk, reports, security, architecture, audit and quality workflows;
- project planning, cross-department reconciliation, implementation batches, pull-request readiness and continuity records.

A field named `reviewer_id`, a workflow state named `REVIEWED`, or an old document describing an independent reviewer does not by itself create a separate-human prerequisite. The current Owner decision supersedes conflicting internal policy text. Historical documents remain historical evidence and must be marked superseded when used as current operating guidance.

## 6. Implementation and migration

- Foundation approval workflows accept direct authenticated Owner decisions from the Submitted state even if a legacy authority-rule row has `independent_review_required=true`.
- Search-disclosure authorization binds directly to the exact Owner decision, exact provider/service/version, exact request/payload digest, source lineage, evidence integrity, expiry and revocation.
- Usage approval, usage-overrun, D03 source-policy and Company Factory verification rely on exact Owner approval plus their relevant evidence, scope, active permission/authority and integrity conditions, not a second reviewer.
- Domain-specific evidence assessment and legal qualification checks remain only where they establish an actual technical or statutory fact; they must not be described as independent-human assurance unless that is genuinely present.
- Legacy records and schemas remain readable. Migrations must be additive and preserve history; no fabricated reviewer records or silent rewriting of historical approvals.

## 7. Effective status

Effective immediately upon Owner approval on 28 December 2026. This decision is the controlling Group-wide policy for all future AI Group and TIA execution. The implementation PR and its exact-head test evidence record the code paths updated in this increment; any remaining legacy code or document conflict must be handled as a migration task, not treated as authority to reinstate the removed reviewer prerequisite.


## 8. Verified implementation record

Implementation PR #2244 was merged at ce5aa4b335e521f01ccc18076b7bc844acb7b160 from exact tested head e9def89677d98fc429ad18fabd3b5fb81af80051. Final Enterprise Batch passed 1,079 tests with 16 skips and zero failures/errors. Exact-head TIA D03 Research Integration, PostgreSQL Persistence Conformance, Trade Claim D03 Integration, Trade Discovery Evidence Chain, D03 Evidence Capture, Group Operating Systems Reference Persistence, W1 EC-06, W1 EC-07, W1 FND-039-042, W1 D05 Census, DB2-L Census and Project Activity Ledger all succeeded. No independent reviewer was fabricated; no self-approval or branch-protection bypass occurred. This records governance/workflow implementation only, not provider activation, external transfer, payment, credential creation or production deployment.
