# W1 — Foundation Helper Fan-In Current-Main Revalidation

**Review date:** 2026-12-10  
**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Purpose:** Refresh the bounded three-helper caller inventory against the exact current-main source, correct the stale TIA helper call count, and reconcile the 77-row D05 disposition counts.  
**Status:** BOUNDED SOURCE REVALIDATION — NO NEW D05 CLASS, NO WITNESS ELIGIBILITY, NO D02 CLOSURE.

## 1. Source blobs inspected

| Source | Current-main blob SHA |
|---|---|
| `src/group_foundation/governance.py` | `40298483fc002e63e66ef121f7b5e5be008a2a94` |
| `src/group_foundation/registry_service.py` | `87e75b258e4ecb73667efdc412db3135e9607faa` |
| `src/tia/application.py` | `43a071f2f7494d21af27d99ef92778a885ef45e9` |

## 2. Current helper fan-in

### 2.1 GovernanceService._audit — four callers

| Source line | Caller | Exact action | Resource type |
|---:|---|---|---|
| 137 | `create_decision` | `decision.create` | `decision` |
| 186 | `transition_decision` | `decision.transition` | `decision` |
| 211 | `create_policy` | `policy.create` | `policy` |
| 235 | `transition_policy` | `policy.transition` | `policy` |

The helper constructs one Foundation AuditEvent per call with event ID `audit:{uuid4().hex}`. Creation uses validated `scope_key`; transition uses persisted `record.scope_key`. Actor is the caller-provided requester/Owner/transition actor as mediated by the Foundation facade; lower-level service methods still accept raw actor strings. Transition rationale is passed to `reason`. The four caller rows remain under their existing EC-03/EC-04 and D05-W1-FND055-001 dispositions. This is source mapping, not trusted actor closure or append-fault evidence.

### 2.2 RegistryService._record_registry_creation — ten callers

| Source line | Caller | Resource type | Scope expression |
|---:|---|---|---|
| 30 | `register_group` | `group` | `group:{record.group_id}` |
| 39 | `register_company` | `company` | `group:{record.group_id}` |
| 51 | `register_business` | `business` | `business:{record.business_id}` |
| 63 | `register_legal_entity` | `legal_entity` | `company:{record.company_id}` |
| 70 | `register_department` | `department` | `organization:central` |
| 77 | `register_employee` | `employee` | `employee:{record.employee_id}` |
| 87 | `register_role` | `role` | `department:{record.department_id}` or `organization:central` |
| 115 | `register_assignment` | `assignment` | exact Business, else Company, else Group from typed record scope |
| 126 | `register_identity` | `principal_identity` | `employee:{record.employee_id}` |
| 139 | `register_reporting_relationship` | `reporting_relationship` | `group:{record.group_id}` |

The helper uses actor `SYSTEM`, action `registry.create.{resource_type}`, outcome `created`, and deterministic event ID `registry:create:{resource_type}:{resource_id}`. Preserve the exact D05 boundary: the eight EC-06 resource values remain Group, Company, Business, LegalEntity, Department, Employee, Role and ReportingRelationship. Assignment remains deferred; PrincipalIdentity remains EC-01. The ten observed helper values do not widen EC-06. Scope strings for employee/identity/organization are not automatically canonical Group/Company/Business scopes.

### 2.3 TIAApplication._audit — 25 callers (corrected from 17)

The current-main source contains **25** call expressions to `TIAApplication._audit`, not 17. The older 2026-12-08 helper register is stale for this source file. The exact call-site inventory is:

| Source line | Caller | Exact action | Resource type |
|---:|---|---|---|
| 110 | `create_trade_request_as` | `tia.request.create` | `trade_request` |
| 118 | `list_trade_requests_as` | `tia.request.list` | `trade_request_collection` |
| 126 | `get_trade_request_as` | `tia.request.read` | `trade_request` |
| 150 | `list_discovery_candidates_as` | `tia.discovery.candidates.list` | `discovery_candidate_collection` |
| 169 | `transition_trade_request_as` | `tia.request.transition` | `trade_request` |
| 189 | `create_counterparty_as` | `tia.counterparty.create` | `counterparty` |
| 197 | `get_counterparty_as` | `tia.counterparty.read` | `counterparty` |
| 213 | `list_counterparty_evidence_as` | `tia.evidence.list` | `evidence_collection` |
| 231 | `add_evidence_as` | `tia.evidence.add` | `evidence` |
| 242 | `run_discovery_as` | `tia.discovery.run` | `trade_request` |
| 283 | `decide_discovery_candidate_as` | `tia.discovery.run` | `discovery_candidate` |
| 304 | `decide_discovery_candidate_as` | `tia.counterparty.create` | `counterparty` |
| 308 | `decide_discovery_candidate_as` | `tia.discovery.run` | `discovery_candidate` |
| 324 | `inspect_counterparty_website_as` | `tia.evidence.add.website_inspection` | `evidence` |
| 325 | `inspect_counterparty_website_as` | `tia.website.inspect` | `counterparty` |
| 349 | `record_verification_as` | `tia.verification.record` | `verification_check` |
| 361 | `list_verification_checks_as` | `tia.verification.list` | `verification_check_collection` |
| 381 | `create_rfq_as` | `tia.rfq.create` | `rfq_draft` |
| 391 | `get_rfq_as` | `tia.rfq.read` | `rfq_draft` |
| 438 | `submit_rfq_for_approval_as` | `tia.rfq.submit_for_approval` | `rfq_draft` |
| 450 | `receive_offer_as` | `tia.offer.receive` | `supplier_offer` |
| 463 | `list_offers_as` | `tia.offer.read` | `trade_request` |
| 482 | `analyze_offers_as` | `tia.analysis.run` | `commercial_analysis` |
| 504 | `record_offer_risk_review_as` | `tia.risk.review` | `offer_risk_review` |
| 523 | `generate_report_as` | `tia.report.generate` | `tia_report` |

The helper creates event ID `tia-audit:{uuid4().hex}`, actor from the Foundation-authorized employee context, scope `business:{business_id}`, and outcome `completed`; it does not pass a reason. Several newly visible actions are collection/list observations and candidate decisions. Do not treat the 25 callsites as 25 distinct actions or as proof that every route is deployed. The list is exact source call-site evidence only.

The helper uses a trusted `TrustedRequestContext` path through `_authorize`; `_authorize_business` resolves an existing Business to its typed Group/Company/Business Scope. Its missing-Business branch delegates to a separate Foundation access-denial path. This callsite register does not prove complete public API reachability, active permission catalogue membership, per-call transaction ownership, or append/ack fault behavior.

## 3. Test evidence and limits

| Test module | Current-main blob SHA | What the inspected tests support | Limit |
|---|---|---|---|
| `tests/test_tia_application.py` | `5d7051e8b978136984d9aef9a3cf93defb256f63` | Trusted actor derivation and audit presence for request create/read; forged context rejection before write; cross-Business read denial. | Does not exercise all 25 helper callsites, every listed action/resource pair, append rejection/append-then-error/lost acknowledgement, or every transaction boundary. |
| `tests/test_decision_policy_governance.py` | `15af600211dd375565113a0bb26732fd44a67a63` | Decision lifecycle, Owner/SoD checks, invalid transitions and scope rejection. | Not a per-producer append fault/acknowledgement suite for all four helper callers. |
| `tests/test_foundation.py` | `8ef7bca190c7d3dea5e8fad59538d6fc70d52901` | Exercises registry creation/setup and selected access-control behavior. | Does not constitute a dedicated ten-caller registry audit mapping and append-fault matrix. |

No new test command was run as part of this source inventory. Existing exact-head CI results on unrelated/documentation PRs are not a substitute for per-callsite fault coverage.

## 4. D04 / D05 / D02 boundaries retained

- D05-W1-FND055-001 remains the exact Governance helper row disposition; no new actions or outcomes are added.
- EC-06 remains limited to its eight approved resource values. Assignment remains deferred and PrincipalIdentity remains EC-01.
- TIA helper callsites remain EC-08 application audit events. They are distinct from ToolBroker `tia.tool.invoke`, SecretAccessAuditEvent, Group Tool witness events and source-outbox relay streams.
- The D04/D05 metadata decision excludes raw `reason` and its digest by default; `actor_id` is not automatically included; `resource_id` and `correlation_id` require exact schedule approval. The metadata-linkage fingerprint is not a full source-record digest.
- Foundation `scope_key` remains opaque. No parsing, prefix matching, inference or broadening. Exact versioned source-to-authorized-scope resolution remains a prerequisite.
- Generic typed Foundation append acknowledgement, exact same-event read-back, transaction-owner binding, complete historical enumeration, independent witness/anchor custody, D01 operations and AD-040 remain open.
- No producer migration, witness bridge, runtime, schema, API, permission, credential, key, provider, retention, export, deployment or production behavior is authorized or changed.

## 5. Disposition

This revalidation corrects the helper fan-in source count and documents source/test limits. It does not close any D05 policy row beyond already recorded decisions, does not close D02 technical mapping, does not establish exhaustive producer coverage, and does not close W1/#521. W0 remains active; W2 remains gated.
