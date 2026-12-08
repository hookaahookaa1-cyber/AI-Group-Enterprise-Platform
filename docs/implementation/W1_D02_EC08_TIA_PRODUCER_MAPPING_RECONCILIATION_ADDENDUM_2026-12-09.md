# D02 W1 — EC-08 TIA Producer Mapping Reconciliation Addendum

**Document ID:** D02-W1-EC08-PRODUCER-MAP-002  
**Date:** 2026-12-09  
**Source baseline:** `main` at `6e82e5cc4c56735e0a6e2b7e0533b430c17dc09b`  
**Policy basis:** D05-W1-EC08-001 (bounded action list only)  
**Related evidence:** D04 TIA ToolBroker core provenance proposal; D04 TIA commercial application audit provenance proposal; D04 TIA source-record minimization proposal; D02 TIA Foundation append acknowledgement/read-back proposal; D02 cross-class audit reconciliation draft  
**Status:** D02 SOURCE-MAPPING ADDENDUM — DRAFT / NOT ACCEPTED  
**Authority boundary:** Source reconciliation only. No D02 contract, D05 policy change, API/schema/runtime authorization, production operation or phase acceptance.

## 1. Purpose

The current D02 cross-class draft describes EC-08 at class level. This addendum reconciles the two distinct TIA application-side Foundation AuditEvent producer paths against the exact D05 EC-08 action boundary and the recently merged D04 source-record reviews.

It does not claim an exhaustive repository-wide producer census or production composition. It records bounded source facts and leaves unproven call sites, external effects, append outcomes and production bindings explicitly OPEN / UNKNOWN.

## 2. Exact D05 EC-08 boundary

The D05 decision approves only these bounded source action values:

- Trade request and counterparty: `tia.request.create`, `tia.request.read`, `tia.counterparty.create`, `tia.counterparty.read`.
- Evidence, discovery, website inspection and verification: `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`.
- RFQ and supplier offer: `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.offer.receive`, `tia.offer.read`.
- Analysis, risk and reporting: `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`.
- ToolBroker: `tia.tool.invoke`.

No wildcard `tia.*` coverage is inferred. `tia.rfq.dispatch` remains the Foundation approval-request action in EC-03; it is not an EC-08 outbound dispatch event or proof of delivery. EC-05 evidence registry, EC-07 task/output, EC-09 provider/model accounting, EC-10 Group Tool witness and EC-12 SecretAccessAuditEvent remain separate.

## 3. Producer crosswalk

| Producer | Exact source boundary | Actor source | Resource and scope | Outcome semantics | Identity/correlation |
|---|---|---|---|---|---|
| TIA commercial application | `src/tia/application.py::TIAApplication._audit`; call sites cover the D05 commercial application actions listed in §2 | Authenticated Foundation `TrustedRequestContext.principal.employee_id`, returned after scoped authorization | Call-site resource type/ID; `scope_key=business:{business_id}`; full Group/Company/Business tuple is not persisted in the event | Helper writes fixed `completed`; does not enumerate pre-service denial, not-found, validation, append failure or external adapter result | Fresh random `tia-audit:{uuid4().hex}` per helper call; no producer correlation ID or stable transition ID supplied |
| TIA ToolBroker invocation | `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink` called by `src/tia/agents/tool_broker.py::ToolBroker.invoke`; action `tia.tool.invoke` | `context.worker_id` in policy-bound mode; otherwise `context.role.role_id` (role label, not a human employee identity) | Fixed resource type `tia_tool_invocation`; resource ID is task ID; sink serializes one opaque scope key, preferring Business, then Company, then Group | Observed source outcomes include started/completed/replay/pre-provider denials/stale-lease/fence-unavailable/outcome-unknown; operation outcome is not append acknowledgement | Fresh random Foundation event ID per call; task correlation passed through; task/tool/idempotency/attempt references are distinct identities |

These producer paths share the Foundation `AuditEvent` envelope but are not semantically interchangeable. Their actor namespaces, scope serialization, resource meanings, action values, outcome vocabularies and operation sequencing differ.

## 4. Field-level source facts and D02 treatment

### 4.1 Application producer

- `event_id`: random per helper call; no stable operation/transition identity.
- `actor_id`: employee ID from the authenticated request context; principal ID, role and credential provenance are not separately recorded in this event.
- `action`: fixed call-site value; reconcile each value to the exact D05 list, not a wildcard.
- `resource_type/resource_id`: call-site values. For `tia.offer.read`, the event identifies the parent request whose offers were listed, not each child offer.
- `scope_key`: Business key only. Full ancestry and historical parentage are not provable from this event alone.
- `outcome`: fixed `completed`; must retain narrow source semantics and must not imply external delivery or append COMMITTED.
- `reason/correlation_id`: not supplied by this helper.
- `occurred_at`: Foundation model default at event construction; not proven operation-start, adapter-effect, supplier-receipt or transaction-commit time.
- `append_audit`: called directly; repository contract returns `None`; no typed acknowledgement or exact-event read-back is exposed by this helper.

### 4.2 ToolBroker producer

- `event_id`: random per sink call; retries do not reuse a stable transition ID in current source.
- `actor_id`: worker ID on the policy-bound path, role ID in role-only mode. The sink does not authenticate or normalize actor identity itself.
- `action/resource_type`: fixed `tia.tool.invoke` / `tia_tool_invocation`; resource ID is task ID.
- `scope_key`: most-specific key selected from typed Scope; other parent identifiers are not stored in typed fields.
- `outcome`: source-native execution disposition; current sink does not enforce a closed allowlist. It is not Foundation append state.
- `correlation_id`: task-supplied correlation passed through; no causation or completeness guarantee.
- `occurred_at`: Foundation event-construction default, not a separately captured provider-operation time.
- `append_audit`: repository returns `None`; broad filtered list API is not an exact-event/complete-history proof.

The merged D04 proposals are bounded records/provenance recommendations only. Their proposed dispositions remain NOT ACCEPTED pending the D04/D02/Architecture-Security and other applicable gates.

## 5. Transaction, read and external-effect boundaries

### Application producer

1. Several mutating operations wrap local repository work and Foundation audit append in a Foundation repository transaction. The exact transaction connection and outer-transaction ownership still require D02 source/test reconciliation.
2. Read methods append audit after the read/list has returned and are not all wrapped with the read in one explicit transaction. Data may have been accessed before append rejection or lost acknowledgement.
3. Discovery and website inspection call adapters while a local Foundation transaction is open. Local rollback cannot prove that an external/provider-side effect did not occur.
4. RFQ submission creates/reuses a Foundation approval request with action `tia.rfq.dispatch`, transitions the draft to `ready_for_approval`, and emits `tia.rfq.submit_for_approval`. This is not outbound delivery evidence.

### ToolBroker producer

1. Start audit is attempted before adapter entry; terminal audit follows adapter/ledger processing.
2. The invocation ledger has logical identity `(task_id, tool_ref, idempotency_key)`, while attempt ID, audit transition ID, Foundation event ID and correlation ID serve distinct purposes.
3. A known operation denial/result may coexist with unresolved audit append state. A terminal append failure after adapter entry does not authorize adapter replay.
4. Current source characterization does not prove production runtime composition, independent durability, complete history or an operator recovery path.

## 6. Cross-producer D02 requirements

D02 must define and test the following without collapsing the two producers:

1. **Actor binding:** prove the application employee ID and ToolBroker worker/role values from authenticated source contexts. Do not equate role ID with employee identity. Prove caller/tool payload cannot spoof actor or exact scope.
2. **Scope:** preserve each producer's exact source value. Any canonical Group/Company/Business ancestry must come from a trusted, versioned, historical resolver; no parsing or current-state inference.
3. **Action coverage:** map every reachable call site and dynamic action expression to the exact D05 EC-08 values. Any unlisted value remains outside the approved boundary or UNKNOWN pending D05.
4. **Stable event identity:** allocate/persist a stable ID for each semantic transition before append; same ID/same immutable content is idempotent; same ID/different content is conflict. Start and terminal transitions remain distinct.
5. **Append result:** establish COMMITTED / REJECTED / UNKNOWN (or an explicitly justified source-specific equivalent) with transaction-owner semantics, exact-event read-back and complete/consistent lookup requirements.
6. **Read-after-access:** fault-inject successful application read followed by append rejection, append-then-error, lost commit acknowledgement and restart. Keep data-access outcome separate from audit-delivery state.
7. **External effects:** test adapter effect followed by local rollback/append ambiguity. Preserve UNKNOWN and prohibit blind repeat when duplicate external work is possible.
8. **Tool lifecycle:** test start append failure before adapter entry, stale lease, replay, pre-provider denial, adapter-entered outcome_unknown, terminal append rejection and lost acknowledgement. Preserve invocation ledger and no-replay guarantees.
9. **RFQ semantics:** separately test EC-08 submit-for-approval, EC-03 approval request/ApprovalRecord and any future outbound dispatch producer. Do not claim dispatch without a real sender, recipient, provider receipt and terminal result.
10. **Minimization:** preserve bounded identifiers/digests/references only where D04/D02 justify them; exclude raw commercial/tool/provider/evidence payloads, contact details, credentials, secrets and raw exception text.
11. **Completeness:** filtered list APIs without pinned snapshot/high-water/count/terminal proof cannot establish complete history. Missing enumeration/receipt evidence remains UNKNOWN / NOT_PROVABLE.
12. **Production boundary:** test SQLite/in-memory/fake sinks do not prove production source selection, independent failure domain, backup/restore, retention or AD-040 assurance.

## 7. Required conformance evidence

| Test group | Minimum evidence |
|---|---|
| Application actor/scope | Concrete Foundation request context through TIA application and repository; spoofed actor, wrong Business/Company/Group and revoked/expired authorization denials |
| ToolBroker actor/scope | Concrete policy-bound task claim/attempt, authenticated principal, worker equality, role assignment, exact Scope and concrete Foundation sink; role-only remains separately characterized |
| Event identity/append | Stable transition IDs, same-ID duplicate, conflicting immutable content, append reject, append-then-error, lost commit ack, restart and exact-event read-back |
| Application read/adapter | Read completed then append failure; adapter effect then local rollback/append ambiguity; no false no-effect or blind retry |
| ToolBroker lifecycle | Start/terminal append faults at each boundary; invocation ledger state and adapter non-replay preserved |
| RFQ approval/dispatch | Approval request and TIA transition distinct; no dispatch claim without actual outbound source/receipt/terminal outcome |
| Minimization | Sentinel commercial, personal, document, provider, secret and exception data excluded from persisted event, logs and errors |
| Completeness | Snapshot/high-water/count/cursor/gap/duplicate/terminal tests or explicit NOT_PROVABLE disposition |

Existing tests and D04 proposals are evidence inputs, not proof that these end-to-end tests already pass. Exact test inventory and uncovered branches remain to be reconciled.

## 8. Open D02 work items

| ID | Open item | Closure authority/evidence |
|---|---|---|
| EC08-D02-01 | Exhaustive action/call-site/dynamic-value inventory and production reachability | D02 source census; D05 for any boundary change |
| EC08-D02-02 | Trusted application employee vs ToolBroker worker/role actor binding | D02 + Architecture/Security + D05 role-only disposition |
| EC08-D02-03 | Full scope provenance and historical ancestry | D02 + Architecture/Security |
| EC08-D02-04 | Stable event/transition identity and typed append/read-back contract | D02 + Architecture/Security; D04 field/minimization conditions |
| EC08-D02-05 | Read-after-access append failure and adapter external-effect ambiguity | D02 + D01 + D04 |
| EC08-D02-06 | Closed versioned outcomes and operation-vs-append-state separation | D02 + D05 |
| EC08-D02-07 | Exact history enumeration/completeness and historical-read access evidence | D02 + D04 + D05 |
| EC08-D02-08 | Integrated tests and production composition evidence | D02 + Architecture/Security; AD-040 independent challenge |

## 9. Status and non-authorization

This addendum improves the EC-08 source map but does not close D02-X-06 or any other D02 blocker. It does not accept the D02 envelope, append API, event schema, actor resolver, scope resolver, stable ID strategy, retention/access/export rules or runtime changes. It does not amend D05-W1-EC08-001 or authorize outbound RFQ dispatch, supplier/buyer outreach, provider usage, replay, deployment or production activation.

**Status: DRAFT / NOT ACCEPTED.** D01 operational handling, D04 records/lifecycle review, D05 policy conditions, Architecture/Security review, AD-040 independent assurance and Owner-reserved decisions remain applicable. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
