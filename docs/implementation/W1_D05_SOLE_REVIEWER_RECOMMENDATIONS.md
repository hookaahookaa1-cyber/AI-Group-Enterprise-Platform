> **Superseded for current project execution by DEC-AUTH-005 (28 December 2026):** no separate independent human reviewer or reviewer committee is a mandatory Group-wide prerequisite. The assistant performs integrated functional assessment and automated challenge; the Owner remains the final human authority. Any narrow licensed/statutory qualification requirement remains action-specific and must be grounded in law or binding contract.

# W1 D05 Sole-Reviewer Recommendations — Historical / Superseded

**Document type:** Independent reviewer recommendation — not an approved policy decision  
**Review date:** 2026-12-04  
**Decision basis:** DEC-W1-001 (responsibility allocation only)  
**Inputs:** `W1_D05_PROPOSED_AUDIT_EVENT_CLASS_CATALOGUE.md`, `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`, `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`, current implementation observations recorded by PR #846  
**Reviewer scope:** Source traceability, class-boundary coherence, evidence-path separation, and dependency-safe recommendations

> **Authority boundary:** This document records the sole available reviewer's recommendations. It is not a D05 policy approval, Owner/CEO approval, legal opinion, AD-040 independent assurance report, or authorization for schema/runtime/permission/production changes. Under DEC-W1-001, D05 remains the accountable policy steward; reserved Owner/CEO authority remains unchanged.

## 1. Executive disposition

The 12 proposed classes are a useful starting taxonomy, but they should not all be accepted unchanged. The current source inventory demonstrates several distinct event/evidence models and materially different control purposes. The recommendations below are deliberately provisional.

| Proposed class | Reviewer recommendation | Rationale / condition |
|---|---|---|
| W1-EC-01 Identity, Authentication & Session | **Recommend approve as a provisional class** | The producer inventory contains workforce, workload and external identity authentication/lifecycle actions. Keep these as explicit subtypes or separately mappable families; preserve denied and failed outcomes where emitted. |
| W1-EC-02 Access, Permission & Authority Changes | **Recommend approve as a provisional class** | Grants, revocations, role permissions and authority-rule transitions share a coherent access-control objective. Distinguish privileged, temporary and emergency changes in the eventual policy mapping; do not infer that all reads are audit-significant. |
| W1-EC-03 Approval, Decision & Reserved Authority | **Recommend approve as a provisional class** | Approval requests, reviews, final decisions and reserved-authority evidence share a clear accountability objective. Require traceability from the decision to the exact action it authorizes; Owner/CEO authority remains separately governed. |
| W1-EC-04 Policy, Governance & Control Configuration | **Recommend revise / split** | Policy and segregation-of-duties configuration changes are distinct from operational catalog-approval case lifecycle events. Keep separate sub-classes or separate class IDs so a catalog workflow event is not mistaken for a policy change. |
| W1-EC-05 Evidence, Records & Audit-History Access | **Recommend approve as a provisional class** | Evidence registration, integrity checks and access to evidence/audit history form a coherent evidence-control family. Keep read/access actions distinguishable from integrity/state-changing actions and minimize payloads. |
| W1-EC-06 Registry, Ownership & Entity Changes | **Recommend revise / split** | Ordinary registry creation and Owner-attributed registry writes have different authority and risk semantics. Preserve separate action families and attribution; the ten enumerated resource values are bounded to inspected call sites, not a repository-wide census. |
| W1-EC-07 Workflow, Task & Operational Output | **Recommend defer pending scope refinement** | The candidate combines task binding, Company Factory preparation/provisioning, catalog workflows and output review. These producers do not yet demonstrate one consistent control purpose or evidence path. D02 should complete the producer census and D01 should distinguish audit-worthy state transitions from operational telemetry before class boundaries are fixed. |
| W1-EC-08 TIA Commercial Process & Tool Activity | **Recommend approve as a provisional class** | The TIA application actions describe a coherent commercial-intelligence lifecycle. Preserve draft, submit-for-approval, dispatch-requested, received and reviewed distinctions. A `tia.rfq.dispatch` audit action alone is not proof of external delivery. |
| W1-EC-09 Provider, Model & Usage Accounting | **Recommend revise / split** | Provider reconciliation/usage settlement and model invocation lifecycle are related but have different source authorities and evidence semantics. Separate provider-side execution/settlement from model-usage accounting, retaining correlation where available and not treating a provider assertion as independently verified receipt. |
| W1-EC-10 Group Tool Execution & Witness Proof | **Recommend revise / separate evidence layers** | Keep the Group Tool execution event, PREPARED/COMMITTED witness intent/receipt, and recovery proof as distinct records/evidence layers. They may be governed by a related control family, but must not be collapsed into one event or treated as proof that Foundation `AuditEvent` is witnessed. |
| W1-EC-11 Recovery, Reconciliation & Evidence-Completeness Operations | **Recommend defer as an event class; retain as control/evidence states** | History-Proof, checkpoint, recovery-source and reconciliation outcomes are currently reference/control evidence, not a demonstrated uniform business-event producer family. Preserve states such as VERIFIED, UNKNOWN/NOT_PROVABLE and CONFLICT/QUARANTINE in a separate evidence-state/control model unless D05 identifies a concrete event producer and policy purpose. |
| W1-EC-12 Secrets & Credential Material Lifecycle | **Recommend approve as a provisional class** | `SecretAccessAuditEvent` is a distinct model with metadata-only lifecycle actions and a test/development in-memory sink. Keep it separate pending D05's final mapping; do not record secret bytes, and do not imply durable production audit anchoring. |

## 2. Cross-class recommendations

### 2.1 Scope and mapping

- Treat a policy class as a control-purpose category, never as a copy of a producer action string.
- Do not classify every read/list action as audit evidence by default. Decide significance by control purpose, sensitivity and misuse risk.
- Keep the 12 IDs provisional until D05 records the final mapping. Where this review recommends a split, retain the original ID as a parent grouping only if the catalogue's versioning rules explicitly support parent/sub-class relationships.
- Keep operational telemetry outside the audit catalogue unless a documented control objective makes it audit-relevant.

### 2.2 Outcome coverage

- Include success, denial, failure, replay and outcome-unknown states where the producer actually emits them and where they are relevant to the class objective.
- Do not invent missing outcome values or infer a successful terminal state from an attempted action.
- Treat outcome-unknown as unknown; it is not equivalent to success, failure, confirmed loss or permission to retry.

### 2.3 Attribution and event contract

The Implementation Master Blueprint's common event identity/correlation/entity/business/time/source/type/schema-version fields are appropriate design inputs. The current Foundation `AuditEvent` inventory records event ID, actor ID, action, resource type/ID, scope key, outcome, reason, occurrence time and correlation ID; it does not currently expose every Blueprint field, a policy-class identifier, schema version, source-outbox identity or witness reference. D02 must map these differences in a versioned proposal rather than documenting the target contract as already implemented.

### 2.4 Evidence authority and separation

- Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, and secret `SecretAccessAuditEvent` are separate models and evidence paths.
- Source outbox delivery to Foundation does not establish Group Tool witness coverage.
- A Group Tool witness receipt does not establish that a Foundation event was automatically transformed or witnessed.
- A source-signed receipt is evidence of a source assertion, not by itself proof of physical durability or independent administration.
- Keep source event, append record, witness intent/receipt and recovery proof separately identifiable and correlated.

### 2.5 Sensitivity and minimization

- Never place secret bytes, credentials, tokens, prompts, model outputs or unnecessary commercial payloads in audit evidence.
- Prefer minimized references, identifiers, outcome codes and integrity digests where justified.
- Define access to audit records separately from the authority to perform the underlying business action.

### 2.6 Records lifecycle, exceptions and operations

- Retention, deletion, legal hold, access and disposal remain deferred pending D05 legal/compliance constraints and D04 records-lifecycle advice. No duration or storage provider is selected here.
- Incomplete enumeration, missing high-water/snapshot evidence or unavailable sources must remain UNKNOWN / NOT_PROVABLE.
- Immutable identity/content or scope conflicts should be quarantined; a reconciler must not repair, acknowledge, replay or mutate records.
- D01 owns operational acknowledgement, quarantine, incident and replay coordination design; this does not grant replay/restore permission.

### 2.7 Independent assurance and reserved authority

- AD-040 must independently assess control design and evidence. The sole-reviewer recommendation in this document does not replace AD-040 or satisfy its independence requirement.
- Owner/CEO reserved decisions remain reserved. No recommendation here authorizes a binding commercial, financial, legal, security, permission, retention, restore or production decision.

## 3. Required follow-on work

1. **D05:** consider each recommendation above and record an explicit policy disposition, rationale, source references, conditions and any reserved approval. Any split/reclassification must be reflected in a versioned catalogue.
2. **D02:** after D05 disposition, complete the bounded producer inventory against the relevant source paths and propose the versioned event envelope/class reference and evidence correlation. Do not implement a schema or bridge at this stage.
3. **D01:** define operational lifecycle states and distinguish audit evidence from telemetry; retain UNKNOWN/NOT_PROVABLE and quarantine behavior.
4. **D04 with D05/D02:** identify records-lifecycle and legal/compliance constraints; do not select retention periods without the applicable approval.
5. **Architecture/Security:** review the combined policy and technical contract.
6. **AD-040:** independently test control design, evidence completeness and separation of duties.
7. **Owner/CEO:** decide reserved policy/risk/production matters where required.

## 4. Explicit non-authorization

This reviewer recommendation does not:

- finalize or approve the event taxonomy;
- assign severity, sensitivity or mandatory witness coverage;
- establish complete repository-wide event coverage;
- set retention, deletion or legal-hold rules;
- authorize schema/API changes, Foundation-to-witness bridging, reconciler implementation or production providers;
- grant permissions or authorize replay, restore, append release, credentials or key custody;
- change GAP-06/GAP-07, W1/#521, Phase 6/#455, Group W7 or TIA-after-W7 gates.

**Review conclusion:** proceed to a formal D05 disposition using the recommendations above. Until that disposition and any reserved approvals are recorded, the classes remain Proposed and D02 schema/runtime work remains gated.

> **SUPERSEDED FOR CURRENT GOVERNANCE (28 December 2026):** This is a historical recommendation artifact, not a current operating requirement. Owner decision DEC-AUTH-005 removes mandatory independent human reviewers across AI Group/TIA. Any reviewer/AD-040 recommendations below remain historical context only and must not be used to block execution or Owner decisions. Current controls are assistant-led functional assessment, evidence integrity, automated verification and authenticated Owner approval where reserved. Genuine statutory/professional qualifications remain action-specific where legally required.

