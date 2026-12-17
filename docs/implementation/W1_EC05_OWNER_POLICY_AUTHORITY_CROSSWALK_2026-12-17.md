# W1 EC-05 — Owner Policy Authority Crosswalk for Evidence Access

**Review date:** 17 December 2026  
**Current-main baseline:** `2b9bc68fd52ac86719953b2e62e69d7bb7b696fa` (EC-05 source-gap reconciliation PR #1685)  
**Status:** APPROVED-POLICY INPUTS RECONCILED / D02 TECHNICAL CONTRACT OPEN  
**Related decisions:** DEC-TIA-DATA-001; DEC-GROUP-004; DEC-GROUP-003; D05-W1-EC05-001/002; D01-W1-EC05-EC11-001; D04-W1-EC05-EC11-001; ARCHSEC-W1-EC05-EC11-001.

## 1. Purpose and result

This note reconciles already-approved Owner policy decisions with the open D02 EC-05 evidence authorization design. It corrects a material ambiguity in the older EC-05 draft: uploader/creator identity is provenance, not a default exclusive access right. It also distinguishes ordinary Company/Business Agent reuse from the dedicated central Group Intelligence cross-company read exception.

The policy direction is sufficiently established to guide D02 design. It does **not** itself create a runtime identity, permission catalogue entry, role mapping, scoped grant, API, resolver, storage provider, retention rule or production behavior. Exact source-to-scope binding, action authorization, audit durability and operation outcome contracts remain open.

## 2. Approved policy inputs

### 2.1 DEC-TIA-DATA-001 — ordinary resource reuse

The Owner-approved production-first resource governance decision establishes:

- Business records and evidence are productive resources for authorized Agents.
- Uploader/creator is provenance metadata, not an exclusive access-control principal.
- An otherwise authorized Agent must not be denied solely because another Agent uploaded or created the record.
- Read/retrieve/reuse/compare/analyze/recheck are the low-friction default within the Agent's authenticated business scope and assigned task/capability, without routine per-record approval where no specific risk requires it.
- Authorization still enforces authenticated identity, business/company scope, task/capability authorization, record classification and justified sensitivity restrictions.
- Ordinary Company Agents do not gain access to another Company's restricted records.
- Resource access does not authorize external communication, RFQ dispatch, binding offers, order acceptance, spending, contracting or other separately controlled business actions.

**EC-05 implication:** the current uploader-or-enrolled-Owner gate in `get_evidence_as` and `verify_evidence_integrity_as` is a legacy source behavior, not the target policy. D02 must not preserve uploader exclusivity as the normal read/verify rule. It must design an exact-scope, task/capability- and action-aware authorization path consistent with this decision.

### 2.2 DEC-GROUP-004 — dedicated central Group Intelligence exception

The Owner-approved Group Intelligence decision establishes a separate, dedicated, stable and authenticated central principal for purpose-bound cross-company read and analysis of underlying business records and source evidence where needed for Group-wide opportunity intelligence.

The authority:
- is bound to a recorded Group-wide purpose/task/opportunity and Group scope;
- is enforced at backend/service boundaries;
- retains actor, time, purpose, target scope, source record/evidence references and outcome;
- may inspect relevant underlying commercial facts and evidence, not only metadata or aggregates;
- excludes credentials, API keys, provider secrets, cryptographic keys and tokens;
- does not bypass applicable legal restrictions, privilege or other protected-record limits;
- does not mutate source records, permanently delete, contact counterparties, dispatch RFQs, issue binding offers, accept orders, spend, contract or make reserved commitments.

It is a narrow central exception, not general cross-company permission for ordinary Company Agents.

**EC-05 implication:** D02 must represent this as a distinct principal/purpose-bound authorization case, not by broadening ordinary Company/Business grants or treating every Group-scoped actor as cross-company authorized. DEC-GROUP-004 is an approved design/operating requirement, but its runtime principal, grants and evidence retrieval path are not established by the decision itself.

## 3. Policy-to-source reconciliation

| Topic | Current source behavior / prior draft | Approved policy input | D02 technical consequence |
|---|---|---|---|
| Uploader identity | Metadata read and integrity verify allow enrolled Owner or original uploader | DEC-TIA-DATA-001 rejects uploader exclusivity as a general resource rule | Replace uploader-only eligibility with authenticated task/capability + exact resource-scope authorization; keep uploader as provenance |
| Same-business reuse | Current facade does not prove role/assignment/permission/scope checks | Authorized Agents may reuse records from other Agents in their permitted business scope without routine per-record approval | Positive tests must prove cross-uploader same-scope reuse when task/capability authorization is valid |
| Cross-business isolation | No exact-scope check in evidence facade | Ordinary Company Agents remain isolated from another Company's restricted records | Negative tests must reject Company/Business ancestry mismatch before content/metadata disclosure or mutation |
| Group Intelligence | No source evidence of a dedicated runtime principal/complete access path | DEC-GROUP-004 authorizes the design of a dedicated purpose-bound central principal | Separate principal, purpose/task, Group authority and exact source retrieval contract; do not grant cross-company access to ordinary Agents |
| Owner behavior | Legacy code has enrolled-Owner bypass | Neither decision creates a blanket Owner evidence read/verify bypass or an uploader/Owner exception matrix | D05/Owner policy must resolve any exceptional Owner path explicitly; no implicit bypass |
| Evidence content vs metadata | Current facade exposes metadata read and integrity verification; no general content download/export facade found in bounded review | Group Intelligence may require underlying source/evidence detail inside its approved service boundary; export/provider transfer remains separately controlled | D02 must distinguish metadata read, internal evidence/content retrieval for analysis, integrity verification, history read and export/transfer; do not infer an existing download API |
| External actions | Evidence/resource access is a separate capability | Both decisions preserve separate commercial/reserved action authorization | No EC-05 read permission may imply contact, RFQ dispatch, offer, order, spending or commitment |

## 4. Permission vocabulary and catalogue status

D05-W1-EC05-001 approves EC-05 as a policy event class and names bounded audit-event families: `evidence.register`, `evidence.integrity_check`, `evidence.metadata_read`, `evidence.integrity_verify` and `audit_history.read`. It does not approve corresponding permission IDs.

The older D02 draft proposes:
- `evidence.register`
- `evidence.metadata.read`
- `evidence.integrity.verify`
- `evidence.history.read`

These remain proposals, not approved permission-catalogue entries or grants. An audit event name is not automatically a permission identifier.

The bounded current-main catalogue review found:
- the test fixture `tests/permission_fixtures.py` creates/activates test permissions and is not a production bootstrap;
- no current production permission-catalogue seed/activation path or live catalogue snapshot was established in the inspected source/docs;
- EC-05-002's existing `research.read` applies only to the bounded `research.source.coverage.read` metadata action on `research_source_coverage_collection`; it does not authorize evidence registration, content retrieval, integrity verification, history access, export or download.

D02 must map each actual action to the accepted permission-catalogue lifecycle and actor/scope model. Do not create or grant any permission based only on this crosswalk.

## 5. Existing departmental dispositions — exact boundaries

- **D05:** D05-W1-EC05-001 is APPROVE-WITH-CONDITIONS for the EC-05 policy-class boundary only. It does not grant access or approve implementation, schema, storage, retention, download/export or production operation.
- **D01:** D01-W1-EC05-EC11-001 is ACCEPT-WITH-CONDITIONS for operational handling objectives: preserve DENIED, preserve UNKNOWN, quarantine unresolved states, prohibit blind retries, and handle scoped orphans through read-only discovery/operator review. It is not technical or production acceptance.
- **D04:** D04-W1-EC05-EC11-001 is ACCEPT-WITH-CONDITIONS for provenance/minimization/records objectives. Retention, legal hold, deletion, historical-read policy, export and named stewardship remain OPEN.
- **Architecture/Security:** ARCHSEC-W1-EC05-001 and -002 remain HIGH blockers: exact-scope authorization and cross-scope tests; content/metadata split-commit, compensation, lost acknowledgement and complete-history proof. The review is internal and not production security approval.
- **AD-040:** DEC-GROUP-003 supersedes an external independent reviewer appointment as a prerequisite for private internal development and technical progress. AD-040 may remain a documented assurance scope/reference; no independent assurance certification is claimed. This does not waive source review, security controls, exact-scope authorization, failure testing, evidence or Owner-reserved production gates.

## 6. D02 contract decisions still required

The following technical contract questions remain open even though the policy direction above is approved:

1. **Canonical resource resolver:** define source-of-record ancestry for all nine accepted evidence resource types. Caller-supplied Group/Company/Business IDs are not trusted ancestry. Reject unsupported, ambiguous or inconsistent targets before content-store effects.
2. **Ordinary Company Agent authorization:** bind trusted principal/employee/workload, active assignment, task/capability, classification, action and canonical Business/Company scope. Prove that a valid authorized Agent can read/reuse another Agent's evidence in the same permitted scope.
3. **Group Intelligence authorization:** define the dedicated principal identity binding, Group purpose/task/opportunity reference, source retrieval boundary, lawful exclusions and audit outcome. Do not implement as a broad grant to all Company Agents.
4. **Action separation:** decide the exact authorized operations separately: registration; metadata read; internal content/evidence retrieval for authorized analysis; integrity verification; audit-history retrieval; and any export/transfer (which remains separately controlled and unapproved here).
5. **Owner exception:** decide whether any exceptional Owner path is required and its exact scope/action semantics. Do not retain the current Owner bypass merely because it exists in source.
6. **Audit and failure outcomes:** preserve the primary denial if denial-audit append fails; define durable/UNKNOWN handling and avoid fabricating a second event stream.
7. **Registration protocol:** stable operation identity, intent-before-effect, content-store receipt, metadata/audit commit acknowledgement, same-identity read-back, compensation/orphan handling and no blind retry.
8. **History completeness:** define snapshot/high-water/count/cursor/order/gap/terminal proof. Filtered history is not proof of complete history.
9. **Cross-functional evidence:** maintain D01 UNKNOWN/quarantine/no-blind-retry behavior, D04 provenance/minimization, and Architecture/Security negative/fault testing. No external independent reviewer is required for internal progress under DEC-GROUP-003.

## 7. Minimum policy-aligned conformance matrix

Only after the D02 contract is accepted should tests assert:

- Valid authorized Agent A can read/reuse evidence uploaded by Agent B in the same permitted Business/task scope.
- Agent A with Business A scope cannot read, register, verify or enumerate evidence belonging to Business B.
- Caller-supplied ancestry mismatch and stale/revoked assignment fail closed before content-store/read/verify side effects.
- Dedicated Group Intelligence principal can read the underlying records/evidence required for its approved Group purpose across company scopes, while ordinary Company principals remain denied.
- Group Intelligence cannot mutate source evidence, export plaintext, contact counterparties, dispatch RFQs, issue offers, spend or commit.
- Metadata read does not imply content read; read does not imply integrity verify; neither implies history read or export.
- Uploader provenance remains visible but does not confer exclusive access or substitute for authorization.
- Any explicitly approved Owner exception is tested separately; no default bypass.
- Denial-audit append failure preserves DENIED; ambiguous storage/metadata/audit effects remain UNKNOWN and same-identity resolved.
- History gaps, duplicates, cursor/snapshot changes or missing terminal proof yield UNKNOWN / NOT_PROVABLE.

## 8. Current disposition

- Owner policy direction for ordinary resource reuse: **APPROVED** (DEC-TIA-DATA-001).
- Dedicated Group Intelligence cross-company read/analysis authority: **APPROVED as design/operating requirement; runtime NOT IMPLEMENTED / NOT GRANTED** (DEC-GROUP-004).
- EC-05 policy-class boundary: **APPROVE-WITH-CONDITIONS** (D05-W1-EC05-001).
- D02 exact-scope authorization and resource resolver: **OPEN / NOT ACCEPTED**.
- Permission IDs/catalogue activation and grants: **NOT ESTABLISHED / NOT APPROVED by this document**.
- D01/D04: **ACCEPT-WITH-CONDITIONS within bounded remit**.
- Architecture/Security EC-05-001/002: **REVIEWED-WITH-BLOCKERS**.
- AD-040 external reviewer: **NOT AN INTERNAL DELIVERY GATE** under DEC-GROUP-003; no independent assurance conclusion claimed.
- W1/#521: **OPEN / BLOCKING W2**.

No runtime source, tests, permission catalogue, role mapping, grant, identity, schema, API, provider, credential, retention/deletion policy, deployment or production behavior is changed or authorized by this document.
