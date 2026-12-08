# D04 W1 — EC-08 TIA Commercial Application Audit Provenance Proposal

**Document type:** D04 records/provenance field and source-boundary review  
**Date:** 2026-12-09  
**Policy class:** W1-EC-08 / bounded TIA Commercial Process & Tool Activity actions  
**Source baseline:** `main` at `79913e3c6fdbda674ea816fa7c826ea98519faad`  
**Related:** D05-W1-EC08-001; D04-W1-EC05-EC11-001; D04 EC-08 source-record minimization proposal; D04 EC-08 ToolBroker core-field proposal; D02 cross-class reconciliation draft  
**Status:** PROPOSAL FOR D04 / D02 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED  
**Authority boundary:** Records/provenance recommendations only. No D05 scope change, D02 technical contract acceptance, schema/API/runtime authorization or lifecycle approval.

## 1. Purpose and separation

This proposal reviews the TIA commercial application producer implemented by `src/tia/application.py::TIAApplication._audit`. It is separate from:

- TIA ToolBroker invocation events emitted by `FoundationRegistryToolAuditSink` with action `tia.tool.invoke`;
- Foundation approval-request and ApprovalRecord evidence for RFQ approval;
- EC-05 evidence registry/content and audit-history records;
- EC-09 provider/model usage outboxes and relay copies;
- EC-10 Group Tool witnessed events;
- EC-12 SecretAccessAuditEvent.

The application producer writes Foundation `AuditEvent` records, but it is a distinct producer path from ToolBroker. Shared envelope type does not make the source semantics interchangeable. This review does not create or propose a new TIA-local audit stream.

## 2. Current-main source facts

The inspected `TIAApplication._audit(actor_id, action, resource_type, resource_id, business_id)` constructs a Foundation `AuditEvent` with:

1. `event_id=f"tia-audit:{uuid4().hex}"` — a fresh random identifier for each helper call.
2. `actor_id` — passed by the caller after `_authorize` / `_authorize_business`; those methods call Foundation scoped authorization and return `context.principal.employee_id`.
3. `action` — the fixed call-site action string supplied by the application method.
4. `resource_type` and `resource_id` — the call-site resource discriminator and identifier.
5. `scope_key=f"business:{business_id}"` — a Business key, not a separately stored Group/Company/Business tuple.
6. `outcome="completed"` — fixed by the helper for every observed application call.
7. `reason`, `occurred_at` and `correlation_id` — not supplied by this helper; their values follow the Foundation `AuditEvent` model defaults (including record-construction time for `occurred_at` and absent optional values where the model defaults so).

The helper calls `foundation.repository.append_audit(...)` directly. It does not accept a stable source-event ID, operation/transition ID, correlation ID, source occurrence timestamp, typed append acknowledgement or receipt. The repository append interface returns `None` in the inspected contract.

The bounded call-site inventory identifies these application actions:

- `tia.request.create`, `tia.request.read`
- `tia.counterparty.create`, `tia.counterparty.read`
- `tia.evidence.add`, `tia.evidence.add.website_inspection`
- `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`
- `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`
- `tia.offer.receive`, `tia.offer.read`
- `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`

This list is bounded to inspected `src/tia/application.py` call sites and is not a repository-wide producer census. D05's exact action boundary remains authoritative; this proposal does not extend it.

## 3. Field-by-field D04 disposition proposal

| Field | Current application producer semantics | Proposed records disposition | Limitation / required treatment |
|---|---|---|---|
| `event_id` | New random `tia-audit:{UUID hex}` for every helper call | RETAIN as Foundation source-event identity; future D02 contract must define stable identity for retry of the same semantic transition | It is not the request/RFQ/offer ID or a stable transition ID. Fresh UUID per retry cannot resolve ambiguous append. |
| `actor_id` | Authenticated `context.principal.employee_id` returned after Foundation scope authorization | RETAIN verbatim as employee-identity representation | The event stores only the employee ID string; principal ID, role, authorization decision and credential provenance are not separately present. Do not infer or manufacture those values. |
| `action` | Fixed per application call site | RETAIN exact bounded D05-approved action value | Do not treat every `tia.*` value as approved. `tia.rfq.dispatch` is an EC-03 approval-request action, not an application dispatch event. |
| `resource_type` | Call-site discriminator such as `trade_request`, `counterparty`, `evidence`, `rfq_draft`, `supplier_offer`, `commercial_analysis`, `offer_risk_review`, `tia_report` | RETAIN exact source discriminator | Do not normalize distinct resource types into a generic commercial object. |
| `resource_id` | Call-site resource ID; some list/read actions identify the parent request rather than each returned child | RETAIN exact identifier and document what object the action actually identifies | For `tia.offer.read`, the event identifies the request whose offers were listed, not every returned offer. An event must not imply per-offer access evidence. |
| `scope_key` | `business:{business_id}` from the authorized operation context/resource | RETAIN exact opaque Business scope value | The Foundation event alone does not contain Group/Company ancestry or prove historical parentage. Do not reconstruct ancestry from mutable current registry state. |
| `outcome` | Helper hard-codes `completed` after the application method reaches the append call | RETAIN as source-native helper outcome with narrow semantics | It is not a complete outcome vocabulary for denial, not-found, partial work, external effect, append rejection or ambiguous acknowledgement. It must not be read as proof of external delivery. |
| `reason` | Not supplied by this helper | Keep absent unless a separately approved, bounded source purpose requires it | Do not add rationale, full commercial terms, website text, evidence content or raw exception details by default. |
| `occurred_at` | Not supplied by helper; Foundation event default applies at object construction | RETAIN as Foundation record-construction/occurrence timestamp with explicit semantics | It is not necessarily the business operation start, external adapter effect time, supplier receipt time or commit time. |
| `correlation_id` | Not supplied by helper | Do not fabricate; add only through a future approved producer contract where a trusted correlation source exists | Request/resource identity is not a substitute for correlation or causation proof. |

## 4. Actor and scope provenance

### 4.1 Actor

The application helper differs from ToolBroker: application operations pass an employee ID obtained from the authenticated Foundation `TrustedRequestContext`, while ToolBroker currently records a worker ID in policy-bound mode or a role ID in role-only mode.

D04 proposal:
- preserve the application employee ID exactly as emitted;
- do not rewrite it as principal ID or role ID;
- do not merge it with ToolBroker actor fields without an approved trusted identity mapping;
- D02/Architecture-Security must prove the authenticated context and exact operation scope remain bound through the application call;
- distinguish the application employee identity evidence from the separate ToolBroker role/worker attribution issue.

### 4.2 Scope

The helper writes only `business:{business_id}`. Some callers authorize a supplied typed Scope; others resolve Business through the Foundation registry and authorize the resolved Group/Company/Business tuple before returning the employee ID. The final audit event does not preserve that full tuple.

D04 proposal: preserve the exact Business key as source evidence, but classify full organizational ancestry as UNKNOWN / NOT_PROVABLE from this event alone. Do not parse or expand the key and do not infer parent IDs.

## 5. Operation, transaction and append semantics

The source shows different sequencing patterns:

1. **Mutating operations inside a Foundation transaction:** request/counterparty/evidence creation, discovery, website inspection, verification, RFQ creation, RFQ submission transition, offer intake, commercial analysis, risk review and report generation wrap local work plus the application audit append in a Foundation repository transaction in the inspected methods.
2. **Read operations:** request, counterparty, RFQ and offer reads append audit after the repository read/list has returned; the read and append are not wrapped together in an explicit Foundation transaction in those methods. Therefore data may already have been accessed if the append rejects or its acknowledgement is lost.
3. **Adapter operations:** discovery and website inspection call adapters while a local Foundation transaction is open. A local transaction does not make an external/provider-side effect atomic with the local database transaction. If the adapter effect may have occurred before local rollback or audit ambiguity, the external outcome requires separate evidence and may be UNKNOWN.
4. **RFQ approval:** submission creates or reuses a Foundation approval request whose action is `tia.rfq.dispatch`, submits that approval request where needed, transitions the RFQ draft to `ready_for_approval`, and appends `tia.rfq.submit_for_approval`. This is approval preparation/submission evidence, not an outbound RFQ dispatch or delivery event.

The helper has no typed append acknowledgement. A successful method return or a locally open transaction does not by itself establish an independently verifiable, durable Foundation commit receipt. D02 must establish transaction-owner acknowledgement, append rejection/lost-ack behavior, exact-event read-back and no-blind-retry semantics.

## 6. Outcome semantics and event coverage gaps

The fixed `completed` value is the application helper's current source value. It does not encode:
- authorization denial before the application operation reaches the helper;
- not-found or validation failure;
- whether a discovery/website adapter performed an external effect;
- whether a read completed before audit append failure;
- whether Foundation append committed when its acknowledgement was lost;
- whether an RFQ was transmitted to a supplier.

D04 proposal:
- preserve the literal source value; do not retrofit a richer meaning onto historical events;
- D02 must enumerate reachable outcomes and failure points per application action;
- Foundation authorization denials remain attributable to their Foundation source and must not be fabricated as TIA commercial events;
- distinguish operation result from append delivery state;
- classify incomplete append/effect evidence as UNKNOWN / NOT_PROVABLE;
- preserve denial and known operation outcome when audit append fails; route append uncertainty separately under accepted D01/D02 procedures.

## 7. Minimization and prohibited inference

Do not add the following to Foundation application audit metadata by default:
- trade-request, RFQ, offer, analysis or report payloads;
- supplier/buyer correspondence or personal contact details;
- website page text, evidence document bytes or full evidence rationale;
- provider response bodies or raw tool payloads;
- secret material, credentials, tokens or raw exception messages;
- full lists of returned offers when the source event identifies only the parent request.

Stable resource IDs and justified evidence references/digests may be retained only under the approved D02 field contract and D04 records lifecycle review. No field limits, grammar, sensitivity tier, retention duration or historical-read/export permission is invented by this proposal.

## 8. Required conformance and fault tests

Before D04/D02 acceptance or implementation, require tests for:

1. Authenticated employee actor is sourced from Foundation `TrustedRequestContext`; caller/tool payload cannot spoof it.
2. Wrong Business, Company or Group ancestry is denied and cannot be represented as a valid Business scope event.
3. Event ID retry after ambiguous append reuses the same semantic transition identity; same ID/different immutable content conflicts.
4. Read returned successfully followed by append rejection or lost acknowledgement; the record-access outcome and audit-delivery state remain distinct.
5. Mutation and audit append transaction rollback, commit, append-then-error and lost-ack behavior.
6. Discovery/website adapter effect followed by local rollback or append ambiguity; no blind adapter retry and no false claim of no external effect.
7. `outcome="completed"` is not interpreted as external RFQ delivery, provider completion or audit append COMMITTED.
8. `tia.offer.read` records the parent request identity and does not claim each child offer was separately read/audited.
9. `tia.rfq.submit_for_approval`, Foundation approval request action `tia.rfq.dispatch` and any future real outbound dispatch are three distinct semantics/evidence boundaries.
10. Correlation absent remains absent; no resource ID or approval ID is silently substituted.
11. Sentinel payload, document, contact, provider response, credential and raw exception values do not leak into event fields, logs or errors.
12. Exact persisted Foundation event tuple is asserted from trusted request context through the concrete application and repository path; fake helper-only tests are insufficient.

## 9. Open dependencies and proposed disposition

| Dependency | Required authority/evidence |
|---|---|
| Exact application producer/call-site and failure mapping | D02; reconcile with D05 exact action list |
| Employee/principal/role/worker identity relationship across separate producers | D02 + Architecture/Security; retain native actor fields |
| Business scope ancestry and historical provenance | D02 + Architecture/Security; no inferred parent scope |
| Stable event ID, append receipt, exact read-back and transaction-owner semantics | D02 |
| Read-after-access append failure and external adapter effect ambiguity | D02 + D01 |
| Field allowlist, sensitivity, retention, historical-read/export and access history | D04 + D05/Legal + Owner where reserved |
| Independent redaction, failure-domain and recovery assurance | AD-040, independently appointed |

**Proposed D04 disposition:** ACCEPT-WITH-CONDITIONS for the EC-08 TIA commercial application source-record/provenance objectives only, subject to exact source-native field preservation, employee actor provenance, opaque Business scope preservation, explicit narrow `completed` semantics, distinct operation/append/external-effect outcomes, stable source-event identity under D02, read and adapter failure tests, and payload minimization.

**Status remains PROPOSAL — NOT ACCEPTED.** This document does not amend D05-W1-EC08-001, approve external dispatch, accept D02, define schema/API, authorize runtime changes, approve retention/export/access settings, or close W1. D01, D02, Architecture/Security, lifecycle/Owner decisions and AD-040 remain outstanding. No application source, test, schema, API, permission, credential, provider, key, retention/export setting, deployment or production configuration is changed by this proposal.
