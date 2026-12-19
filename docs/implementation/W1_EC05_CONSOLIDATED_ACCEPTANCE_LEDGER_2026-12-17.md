# W1 EC-05 — Consolidated Acceptance Ledger

**Date:** 2026-12-17  
**Source baseline:** main at 3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6  
**Document status:** DOCUMENTATION-ONLY RECONCILIATION — NOT A D02 CONTRACT OR ACCEPTANCE  
**Related:** #521, #904, #1685, #1686, #1687, #1688, #1689; DEC-TIA-DATA-001; DEC-GROUP-004; D05-W1-EC05-001/002; D01-W1-EC05-EC11-001; D04-W1-EC05-EC11-001; ARCHSEC-W1-EC05-001/002.

## 1. Purpose and interpretation

This ledger consolidates the EC-05 evidence-access blockers already identified in the current-main source review and the linked policy/technical records. It makes the next acceptance sequence explicit and avoids duplicating the detailed source maps in PRs #1685–#1689.

It does not select a D02 option, approve a permission identifier, grant access, approve an Owner exception, accept Architecture/Security findings, or authorize runtime/test/schema/API/identity/catalogue changes. A row marked SOURCE-BOUNDED means only that the cited source behavior was inspected; it does not mean the required control is implemented.

## 2. Authority and evidence baseline

| Source | What it establishes | What it does not establish |
|---|---|---|
| DEC-TIA-DATA-001 | Uploader is provenance, not exclusive access; ordinary authorized Agents may reuse resources within permitted business scope/task/capability. | Runtime permission, role mapping, grant, or production behavior. |
| DEC-GROUP-004 | A dedicated, stable, authenticated Group Intelligence principal may perform purpose-bound Group-wide read/analysis subject to exclusions. | Runtime principal, cross-company grant, retrieval API, or broad access for Company Agents. |
| D05-W1-EC05-001 | EC-05 event-class boundary and bounded event families. | Per-action permission IDs, grants, export/download, or complete history. |
| D05-W1-EC05-002 | Narrow D03 research-coverage read under existing research.read. | Evidence registration/content read/integrity/history/export permission. |
| D01-W1-EC05-EC11-001 | Preserve DENIED and UNKNOWN; quarantine unresolved states; no blind retries; read-only orphan discovery/operator review. | Technical transaction/authorization acceptance. |
| D04-W1-EC05-EC11-001 | Conditional provenance/minimization/records acceptance. | Retention, legal hold, deletion, historical-read policy, export, or named stewardship. |
| ARCHSEC-W1-EC05-001/002 | HIGH blockers: exact-scope authorization/cross-scope tests; content/metadata split-commit, compensation, lost ACK and complete-history proof. | Production security approval or independent assurance. |
| #1685 | Source-to-scope map for nine evidence resource types; unsupported/ambiguous ancestry must fail closed. | Complete canonical resolver implementation. |
| #1688 | Source reconciliation for trusted identity, task/capability binding and ancestry/version fencing. | Accepted D02 contract or runtime enforcement. |
| #1689 | Operation vs authorization vs audit-event separation; current action/API boundaries. | Approved permission catalogue or new access path. |

## 3. Consolidated acceptance ledger

| ID | Acceptance requirement | Current evidence / gap | Status | Required closure evidence |
|---|---|---|---|---|
| EC05-01 | Canonical resource-to-scope resolver for all nine accepted evidence resource types; caller ancestry is untrusted. | #1687 maps Group, Company, Business, LegalEntity, Department, Employee, ApprovalRequest, DecisionRecord and PolicyRecord. Department/Employee lack a unique resource-owned Group/Company/Business ancestry; LegalEntity requires authoritative Company parent; Decision/Policy require source-record reread and ancestry rebuild. | **PARTIAL — source map only** | D02 defines per-type resolver contract and unsupported-resource disposition; tests cover valid ancestry, mismatch, missing parent, multiple/ambiguous assignments, stale parent and fail-closed rejection before content or metadata effects. |
| EC05-02 | Ordinary Company Agent authorization binds trusted principal/employee/workload, active assignment, task/capability, classification, action and canonical scope. | #1688 finds TrustedRequestContext has identity/session but no task/capability/resource-purpose context. Foundation scope snapshot checks assignments/roles/permissions/grants but not task/capability. Evidence facade does not consume TaskExecutionEnvelope. | **OPEN — D02 contract + implementation missing** | D02 accepts two independent predicates: Foundation exact-scope authorization AND approved task/capability predicate; typed operation context; negative mismatch/revocation tests; same-scope cross-uploader positive test. |
| EC05-03 | Dedicated Group Intelligence cross-company read is purpose-bound and distinct from ordinary Company Agent access. | DEC-GROUP-004 establishes the policy requirement; no runtime principal, issuer binding, task-purpose binding or complete retrieval path was established. | **POLICY APPROVED / RUNTIME NOT IMPLEMENTED OR GRANTED** | D02 specifies dedicated principal identity, Group purpose/task/opportunity reference, source retrieval boundary, audit outcome and lawful exclusions; tests prove authorized Group read and ordinary-agent denial. No broad Company grant. |
| EC05-04 | Each evidence operation has its own authorization action and permission lifecycle. | #1689 separates registration, metadata read, internal content retrieval, integrity verification, audit-history read and export/transfer. Event names are not permission IDs. Production catalogue/activation and role grants were not established. | **OPEN — no catalogue approval** | D02 maps each action to the governed permission-catalogue lifecycle. Owner/D05 decisions required for any new permission/catalogue/grant. Test metadata-read does not imply content-read, verify, history or export. |
| EC05-05 | Owner/uploader exceptions are explicit; uploader provenance is not authorization. | Current metadata-read/verify source has uploader-or-enrolled-Owner local rule. DEC-TIA-DATA-001 rejects uploader exclusivity; no blanket Owner evidence bypass is approved by the reconciled policy. | **LEGACY SOURCE BEHAVIOR / TARGET EXCEPTION OPEN** | D02/D05 record whether any exceptional Owner path exists and its exact actions/scopes. Positive same-scope cross-uploader reuse and negative out-of-scope tests. Do not retain implicit bypass. |
| EC05-06 | Denial remains denied when denial-audit append fails; uncertainty is separately observable. | Source review found _audit_scope_denial append can replace the primary denial if append raises. D01 accepts preservation/quarantine objectives, but durable independent exception visibility is not proven. | **OPEN — known failure-path gap** | Fault-injection tests for scope/permission/assignment denial plus audit append failure; assert primary denial remains; separately typed UNKNOWN/operational evidence with no sensitive payload and no fail-open path. |
| EC05-07 | Registration has stable identity and explicit content/metadata/audit outcome semantics. | Current registration writes content before metadata/audit transaction and compensates on failure. Separate commit boundaries, lost acknowledgements, failed compensation and restart ambiguity are not proven safe. | **OPEN — Architecture/Security HIGH blocker** | D02 accepts intent/effect/receipt/read-back and same-identity reconciliation semantics; tests for pre/post-write failure, audit rejection, lost ACK, compensation failure, restart, duplicate and orphan enumeration. No blind retry or automatic deletion. |
| EC05-08 | Integrity verification separates access authorization from verification result and persistence outcome. | Access event precedes verifier result; integrity service separately checks size/digest and records result. A pre-operation allowed event is not a successful verification receipt. | **PARTIAL — source behavior mapped** | Typed operation outcome and same-identity resolution; tests for missing content, mismatch, successful verify, update/audit failure and UNKNOWN after possible side effect. |
| EC05-09 | Audit-history read proves bounded, complete enumeration or returns UNKNOWN/NOT_PROVABLE. | Current filtered/sorted history query has no snapshot token, high-water, expected count, bounded cursor, gap/duplicate detection or terminal completeness proof. | **OPEN — Architecture/Security HIGH blocker** | D02 defines snapshot-pinned enumeration and authorization; tests for gaps, duplicates, reordered pages, cursor/filter/scope changes, missing terminal proof and partial/unavailable history. |

## 4. Action boundary: do not infer capabilities

The currently evidenced application facade actions are registration, metadata retrieval, integrity verification and audit-history retrieval. Integrity verification internally retrieves content for digest/size checking. The bounded source review did not identify a general-purpose user-facing evidence-content download/export endpoint.

Therefore:
- internal content retrieval for integrity verification is not an approved general content-read API;
- no download/export/transfer action or permission is inferred;
- a read permission does not imply verification, history, export or external transfer;
- evidence access does not authorize external communication, RFQ dispatch, offers, orders, spending or commitments;
- evidence event/action vocabulary is not automatically a permission ID.

## 5. Minimum ordered closure sequence

1. **D02 contract decision:** resolve EC05-01 through EC05-09, including resolver, two-predicate ordinary-agent authorization, Group Intelligence principal, action mapping, Owner exception, denial outcome, registration lifecycle, verification result and history completeness.
2. **Authority reconciliation:** D05 confirms action/policy and catalogue authority; D01 confirms UNKNOWN/quarantine/no-blind-retry operational handling; D04 confirms provenance/minimization and identifies lifecycle items still open. Do not expand any conditional acceptance by implication.
3. **Architecture/Security re-review:** close ARCHSEC-W1-EC05-001 and -002 with exact-scope negative tests, split-store fault tests, lost-ACK handling and complete-history evidence. Current review remains internal and REVIEWED-WITH-BLOCKERS.
4. **Executable conformance:** only after the applicable contract is accepted, convert the scenarios into tests. PR #904 remains intentionally Draft/red and must not be merged or reported as a passing acceptance test before its expected failure is resolved under an accepted contract.
5. **W1 integration:** reconcile EC-05 evidence with all other W1 workstreams and #521 exit criteria. EC-05 closure alone cannot close W1.

## 6. Work that may proceed now vs gated work

### May proceed within the existing technical delegation
- Source tracing, repository/call-site census and documentation reconciliation.
- Test-only characterization/fakes that do not claim production or conformance acceptance.
- Drafting D02 decision options and precise conformance test plans.
- Reviewing exact-head CI and documenting what it actually proves.

### Requires D02 / Architecture-Security acceptance before implementation
- Runtime exact-scope evidence authorization and canonical resource resolver.
- Task/capability context propagation and enforcement.
- Content/metadata transaction protocol, typed acknowledgement and UNKNOWN reconciliation.
- Complete-history API/proof and action-specific authorization enforcement.

### Requires explicit Owner / policy authority where applicable
- New permission IDs, catalogue activation, role mappings or grants.
- Runtime Group Intelligence principal/identity and cross-company grants.
- Any exceptional Owner evidence-access bypass.
- Retention, legal hold, deletion, historical-read/export policy, provider/key custody, deployment and production activation.

## 7. W1 gate remains independent

Issue #521 remains OPEN / BLOCKING W2. Its parent objective includes shared persistence and transaction contracts, durable audit/witness/outbox, workload identity and credential lifecycle, operator recovery, and Group-engine acceptance. EC-05 is one bounded evidence-access slice and cannot be used as a proxy for those wider exit criteria.

No W1 exit, W2 start, production readiness, independent assurance certification or production activation is claimed by this ledger.

**Disposition:** EC-05 is source-reconciled but not technically accepted. Keep #521 open, #904 Draft/red, and the implementation gates intact.


## 8. Current-main evidence update — 2026-12-19

The following adjacent Foundation workload-auth evidence is now on main:
- PR #1719: PostgreSQL identity-binding read transaction ownership fix; 538 PostgreSQL conformance tests passed.
- PR #1720: shared checksummed migration ownership for workload replay; 542 PostgreSQL conformance tests passed.
- PR #1723: bounded workload-auth denial/rollback matrix; 547 PostgreSQL conformance tests passed.
- PR #1726: commit-ack-loss UNKNOWN characterization; 548 PostgreSQL conformance tests passed and Final Enterprise Batch/D01-D09 succeeded. The caller may still receive an error after session+success-audit commit; same replay identity is consumed and blind retry is rejected. No typed UNKNOWN/status/read-back recovery is implemented.

These results strengthen Foundation workload-auth characterization, but they do not close any EC-05 row. In particular, the evidence service still lacks an accepted exact-scope/task-capability authorization contract, source-record resource resolver, content/metadata transaction protocol, typed receipt/acknowledgement, complete-history proof and operational recovery. The current-main TIA Agent/Runtime census in PR #1728 also found no source call-site construction of the inspected PostgreSQL Agent/Runtime adapters; the source runtime builder remains SQLite-bound.

**Disposition unchanged:** EC-05 is source-reconciled, not technically accepted. D02 EC05-001–009 and Architecture/Security EC05-001/002 remain open; Owner-reserved permission/identity/grant/retention/provider/deployment decisions remain unapproved. #904 stays Draft/red; #521 remains OPEN/BLOCKING W2. No W1 exit or production acceptance is claimed.
