# D04 W1 — EC-08 TIA Tool Audit Core Provenance Fields Proposal

**Document type:** D04 records/provenance field review  
**Date:** 2026-12-08  
**Policy class / producer action:** W1-EC-08 / `tia.tool.invoke`  
**Source baseline:** `main` at `79913e3c6fdbda674ea816fa7c826ea98519faad`  
**Related:** D04-W1-EC01-EC04-001; D04-W1-EC05-EC11-001; D04-W1-EC12-001; D04 EC-08 source-record minimization proposal; D02 versioned audit envelope draft; FND-061 source characterization  
**Status:** PROPOSAL FOR D04 / D02 / D05 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED  
**Authority boundary:** Records/provenance recommendations only. No D05 policy change, D02 technical contract acceptance, schema/API/runtime authorization or lifecycle approval.

## 1. Purpose and scope

The companion D04 EC-08 proposal evaluated the additional invocation references currently concatenated into Foundation `AuditEvent.reason`. This document reviews the core Foundation `AuditEvent` fields used by the TIA ToolBroker sink:

- `event_id`
- `actor_id`
- `action`
- `resource_type`
- `resource_id`
- `scope_key`
- `outcome`
- `occurred_at`
- `correlation_id`

It records what the current source actually asserts, what each field contributes to records/provenance, and what must remain unknown. It does not generalize the conclusions to every Foundation producer: `AuditEvent` is a shared envelope whose field semantics vary by producer. The findings below are specific to `FoundationRegistryToolAuditSink` and `ToolBroker.invoke`.

The proposal also does not merge Foundation AuditEvent with TIA application audit, Group Tool witnessed events, SecretAccessAuditEvent, the invocation ledger, EC-03 approval records, or operational incident/reconciliation records.

## 2. Current-main source facts

The inspected implementation establishes:

1. `FoundationRegistryToolAuditSink.record_attempt` accepts `actor_id`, `task_id`, `correlation_id`, typed Foundation `Scope`, `tool_id`, `idempotency_key`, optional `approval_ref`, `payload_digest`, `outcome` and optional `attempt_id`.
2. The sink rejects missing/blank required strings and non-`Scope` scope input. It does not authenticate the actor, validate actor namespace, impose finite lengths/closed grammars, or prove the supplied scope ancestry.
3. The sink derives one opaque `scope_key`: Business if present, otherwise Company, otherwise Group. It does not persist the other parent IDs in typed Foundation fields.
4. The sink constructs `event_id=f"tia-audit:{uuid4()}"` for each call. It does not accept a stable source event ID from the invocation ledger or return an append receipt.
5. The sink fixes `action="tia.tool.invoke"` and `resource_type="tia_tool_invocation"`; `resource_id` is the task ID.
6. `AuditEvent.occurred_at` defaults to the current UTC time when the Foundation event object is constructed. The sink does not pass a separately captured invocation-start or operation-occurrence timestamp.
7. The sink passes the task's `correlation_id` through unchanged. No correlation-chain completeness or causation relationship is established by that value alone.
8. The Foundation repository protocol exposes `append_audit` returning `None` and filtered `list_audit_events`; it does not establish typed COMMITTED/REJECTED/UNKNOWN acknowledgement, exact event-ID lookup, complete enumeration or a stable source sequence.
9. The broker's audit actor is `context.worker_id or context.role.role_id`. In policy-bound execution, the authorizer path checks the authenticated principal's employee ID equals the worker ID and validates worker/role/scope assignments. In role-only mode, the recorded value is a role ID, not a human employee identity.
10. Tool adapter calls receive `context.role.role_id` as their `actor_id` in both ordinary and secret-aware paths. Thus the audit actor and adapter actor are not necessarily the same identity representation.
11. The broker emits these observed outcome strings: `not_executed_destination_fence_unavailable`, `not_executed_fence_unavailable`, `not_executed_stale_lease`, `idempotent_replay`, `started`, `not_executed_before_provider`, `outcome_unknown`, and `completed`.
12. The outcome records the operation/execution disposition. It does not represent whether the Foundation append itself committed. Start/terminal append failures can leave append state unresolved while preserving a known denial or non-replayable invocation claim.
13. Current sink validation does not enforce a closed outcome allowlist; any non-empty string can pass the sink boundary.
14. The task envelope requires exact Group, Company and Business scope for TIA agent tasks, but the Foundation sink stores only the most-specific selected key. A later reader cannot reconstruct the original complete ancestry from that key alone without a trusted producer-specific resolver and historical registry evidence.

These are current source facts, not production deployment, external identity issuer, durable audit anchor, or independent assurance evidence.

## 3. Field-by-field D04 disposition proposal

| Field | Current source semantics | Proposed D04 records disposition | Reason / limitation |
|---|---|---|---|
| `event_id` | Sink-generated random `tia-audit:{UUID}` for every append call | **RETAIN as source-event identity; require stable identity across same-transition retry in future D02 contract** | It identifies one Foundation event, not the logical tool invocation. Fresh UUID per call is not retry-idempotent and cannot resolve lost acknowledgement. Do not synthesize historical IDs or conflate event ID with task, attempt or idempotency key. |
| `actor_id` | Worker ID in policy-bound mode; role ID otherwise | **RETAIN source-asserted value verbatim; do not normalize or label it as a person without trusted mapping** | Actor provenance is essential. The field is semantically overloaded across two namespaces; role-only value is not an employee. D05/Architecture-Security must decide role-only eligibility and D02 must define trusted actor kind/provenance. |
| `action` | Fixed `tia.tool.invoke` | **RETAIN as exact producer action, immutable for this sink** | It identifies the operation boundary. It is not the policy-class ID; EC-08 remains the D05 class reference. Do not infer broader tool lifecycle actions from this one value. |
| `resource_type` | Fixed `tia_tool_invocation` | **RETAIN as exact resource-type discriminator** | It gives the task resource ID a typed meaning. Do not broaden it to RFQ, offer, counterparty or provider resources. |
| `resource_id` | Task ID | **RETAIN once as the typed resource identity; do not duplicate in `reason`** | It anchors the invocation audit to the task. It does not itself identify the tool invocation or attempt; those are separate identities. |
| `scope_key` | Sink selects `business:{business_id}`, else Company, else Group from typed Scope | **RETAIN exact source value as opaque scope evidence; do not parse or reconstruct ancestry** | D04 cross-class principles require exact scope provenance. GAP-06 found no universal resolver. The single key loses parent IDs and the sink does not independently validate ancestry. Preserve the original key; missing canonical hierarchy remains UNKNOWN / NOT_PROVABLE. |
| `outcome` | Broker's execution result/disposition string | **RETAIN source-native value; define a closed versioned vocabulary in D02 after source-branch inventory** | Preserve distinctions between started, completed, replay, known pre-provider non-execution, fence denials and outcome_unknown. Never normalize away source value. Do not use it as append acknowledgement. |
| `occurred_at` | Foundation default timestamp at AuditEvent construction | **RETAIN as Foundation record-creation/occurrence timestamp with explicit semantics** | It is not proven to be the original invocation start or provider-effect time. If D02 adds operation timestamps, keep source occurrence and envelope/link-recording time distinct; do not backdate or overwrite. |
| `correlation_id` | Passed from task envelope unchanged | **RETAIN when source-supplied and trusted; treat as correlation only** | It links workflow context but does not prove causation, event identity, complete operation grouping or authority. Missing/untrusted values must not be fabricated. |

## 4. Actor provenance: retain distinctions, do not manufacture identity

### 4.1 Policy-bound path

The bounded policy-bound path establishes that:
- task policy names an approved worker and permitted alternate workers;
- worker and role allowlists are checked;
- the worker-specific authorization path authenticates a workload principal;
- the authenticated principal's `employee_id` must equal the claimed `worker_id`;
- the exact task Scope and active role/scope assignment are checked;
- the ToolBroker records `context.worker_id` in Foundation `actor_id`.

This is meaningful source evidence for the policy-bound path. However, the current Foundation AuditEvent stores only the worker ID string; it does not separately persist principal ID, employee ID, role ID, actor kind, credential issuer, audience, token ID or authorization decision reference. The sink itself does not reperform authentication.

### 4.2 Role-only path

When no policy-bound worker is present, ToolBroker records `context.role.role_id`. The source characterization establishes that this is a role label, not an authenticated employee ID. It must not be described as a human actor or silently resolved to an employee.

### 4.3 Proposed disposition

- Preserve the exact current actor string and its source provenance.
- Do not rewrite role IDs as worker IDs, employee IDs or principal IDs.
- Do not infer actor kind from string shape or naming convention.
- D05 must decide whether role-only activity is permitted for this exact action/effect class and what accountable actor evidence is required.
- D02/Architecture-Security must specify a trusted, non-caller-forgeable actor-kind/provenance contract before any normalized actor tuple is added.
- Any future additional actor fields must be justified and minimized; do not automatically copy every available identity attribute into every audit event.
- If the source cannot establish an attributable actor under the approved policy, preserve the source fact and classify attribution as UNKNOWN / NOT_PROVABLE; do not fabricate a human identity.

## 5. Scope provenance: exact value is not complete ancestry

The TIA task envelope uses a typed `Scope(group_id, company_id, business_id)` and requires all three identifiers for the agent task. The audit sink serializes only one level, preferring Business, then Company, then Group. It does not retain the full tuple.

The GAP-06 source inventory confirms:
- there is no universal versioned resolver mapping every Foundation `scope_key` to a canonical Group/Company/Business tuple;
- producer families use different serialization conventions;
- a scope string is not proof of parent-child registry ancestry;
- resource-reference keys are not necessarily organizational authorization scopes;
- current mutable registry state must not be used to rewrite historical scope facts.

**D04 proposal:** preserve the exact opaque `scope_key` as the source-native value. Do not parse it, widen it, fill missing parent IDs, or infer ancestry. A future typed scope reference may be added only under a source-specific D02 resolver contract with historical provenance/version evidence. Until then, full hierarchy is UNKNOWN / NOT_PROVABLE from this Foundation event alone.

## 6. Outcome semantics and append-state separation

The observed broker outcomes are source-native execution dispositions:

| Outcome | Source-grounded meaning |
|---|---|
| `started` | Start audit append returned before adapter entry |
| `completed` | Adapter result was accepted and invocation ledger completed before terminal audit append |
| `idempotent_replay` | Cached read result was returned and replay audit attempted |
| `not_executed_before_provider` | Trusted pre-provider boundary proved provider adapter was not entered |
| `not_executed_stale_lease` | Lease fence prevented execution |
| `not_executed_fence_unavailable` | Required policy-bound lease claim/fence was unavailable |
| `not_executed_destination_fence_unavailable` | Required destination-side atomic idempotency/fencing capability was unavailable |
| `outcome_unknown` | Adapter was entered and effect/usage may have occurred; invocation is non-replayable pending reconciliation |

D04 requires preservation of these original values and their source semantics. A future D02 mapping may add a normalized outcome category only if it also retains the original source outcome and mapping-rule/version.

**Critical distinction:** these values do not describe Foundation append acknowledgement. For example, `started` can be known to the broker while the Foundation append acknowledgement is unresolved; `completed` may be known in the invocation ledger while the terminal Foundation append fails. D02 must model operation outcome and audit-delivery state independently, with COMMITTED / REJECTED / UNKNOWN semantics for the append boundary. No caller-visible denial may be replaced by audit failure.

## 7. Event identity, timestamps and correlation

- `event_id` identifies one Foundation source event. Current per-call UUID generation means a repeated call creates a new event ID; it is not a stable operation identity or retry key.
- `task_id` / `resource_id` identifies the task resource.
- `idempotency_key` identifies a logical invocation within the invocation ledger's task/tool/scope/payload binding.
- `attempt_id` identifies a worker attempt when present.
- `correlation_id` groups workflow-related activity but is not a causation proof.
- `occurred_at` is assigned when the AuditEvent object is created; it is not proven to be a provider-side event timestamp.

D04 supports keeping these identities and times distinct. D02 must decide the stable source-event ID strategy for each audit transition (start vs terminal), transaction owner, immutable content fingerprint and exact-event read-back. A retry after ambiguous append must reuse the same transition identity and immutable content; no blind retry with a fresh UUID. Correlation ID must not be substituted for source event ID, task ID or attempt ID.

## 8. Bounds, formats and minimization

The current sink enforces non-empty text for core string fields, but no finite byte limits, closed syntax or control-character rejection for `actor_id`, `task_id`, `correlation_id`, `outcome`, `scope_key` or `attempt_id`. The fixed `action` and `resource_type` values are constants in this sink. UUID event ID is generated by the sink in a recognizable prefixed form.

D04 does not invent numeric maxima or grammars. D02 must derive them from authoritative identity, task, scope, role, worker and correlation producers, then specify:
- maximum UTF-8 byte length per field and for the complete record;
- closed, versioned identifier grammars and namespaces;
- exact timestamp format/timezone/precision and handling of clock skew;
- finite allowed outcome vocabulary for the producer version;
- control-character, delimiter, whitespace and Unicode-confusable rejection;
- actor namespace and source provenance validation;
- scope source/version binding and rejection of unknown formats;
- event ID namespace/version and stable retry allocation;
- safe compatibility behavior for existing historical records.

No field may be truncated or silently normalized. Raw payloads, secrets, credential/token material, provider responses, full RFQ/offer text, raw exceptions and unnecessary personal/commercial data remain excluded.

## 9. Adversarial and conformance evidence required

Before D04/D02 acceptance or implementation, require tests covering:

1. Actor namespace confusion: worker ID vs role ID vs employee ID vs principal ID; spoofed worker string; role-only actor presented as employee; authenticated principal/claimed worker mismatch; revoked/expired assignment; alternate worker outside allowlist.
2. Scope confusion: Business key from wrong Company/Group; Company-only vs Business scope; missing ancestry; resource-reference key used as organizational scope; stale/moved registry relationships; same textual key from different producer families.
3. Outcome injection: empty, unknown, overlong, control-character and delimiter-injected outcomes; source-native outcome retained across normalized mapping.
4. Append-state separation: known denial plus failed append; started append lost acknowledgement; terminal append failure after ledger completion; outcome_unknown with append failure; no conversion of append failure into allow or operation outcome.
5. Event identity: same transition retried with same stable ID/content; same ID/different content conflict; fresh UUID after ambiguous append rejected; start and terminal transitions have distinct stable IDs; task/attempt/idempotency/correlation/event IDs cannot be interchanged.
6. Timestamp semantics: event creation time vs operation start vs provider time vs link-recording time; malformed timezone/precision; clock skew; missing historical timestamps remain unknown.
7. Correlation semantics: missing/untrusted correlation; collision across unrelated tasks; same correlation with multiple source events; no inferred causation or completeness.
8. Field minimization: payload/secret/credential/token/RFQ/offer/provider-response/raw-exception sentinels injected into each candidate field and all logs/errors; full persisted record inspected.
9. Scope and actor provenance are asserted end-to-end from authenticated task context through ToolBroker and concrete Foundation sink to exact persisted AuditEvent; existing unit tests with fake sinks are insufficient.
10. Append rejection, append-then-error, lost commit acknowledgement, restart, incomplete read-back, transaction-owner commit and rollback cases; UNKNOWN remains UNKNOWN where evidence is insufficient.

## 10. Decisions and evidence still required

| Open item | Required authority/evidence |
|---|---|
| Role-only actor eligibility and exact accountable actor representation | D05 + Architecture/Security |
| Trusted actor-kind/provenance and policy-bound identity bridge | D02 + Architecture/Security |
| Exact full-scope preservation or source-specific resolution | D02 + Architecture/Security; GAP-06 closure evidence |
| Outcome vocabulary/version and operation-vs-append state model | D02 + D05 |
| Stable Foundation event ID, append receipt, exact read-back and transaction ownership | D02 + Architecture/Security |
| Source timestamp semantics and correlation/causation rules | D02; D04 records review |
| Field limits, grammar, classification, retention, historical-read/export and access history | D02 + D04 + D05/Legal + Owner where reserved |
| Independent redaction, failure-domain and recovery assurance | AD-040, independently appointed |

## 11. Proposed D04 disposition and non-authorization

**Proposed disposition:** ACCEPT-WITH-CONDITIONS for the EC-08 Foundation ToolBroker core-field records/provenance objectives only, subject to:
- preserving all source-native core fields and their original values;
- retaining actor provenance without equating role IDs with human identities;
- preserving the opaque source scope value without inferred ancestry;
- keeping operation outcome distinct from Foundation append acknowledgement;
- keeping event, task, invocation, attempt and correlation identities distinct;
- preserving source occurrence/recording-time semantics;
- defining finite, versioned bounds and grammars only from authoritative producers;
- excluding raw payload, secrets, credentials, provider responses, raw exceptions and unnecessary commercial/personal content.

This proposal does not approve an event schema, actor policy, role-only execution, scope resolver, stable ID algorithm, append API, transaction model, normalized outcome vocabulary, retention schedule, sensitivity tier, historical-read/export permission, witness bridge, production repository, runtime/API/schema change, replay, deployment or production activation.

**Status remains PROPOSAL — NOT ACCEPTED.** D02, D05, Architecture/Security, lifecycle/Owner decisions and AD-040 remain outstanding. No application source, test, schema, API, permission, credential, provider, key, retention/export setting, deployment or production configuration is changed by this document.
