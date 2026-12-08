# D04 W1 — EC-08 TIA Tool Audit Source-Record Minimization Proposal

**Document type:** D04 records/provenance decision proposal  
**Date:** 2026-12-08  
**Policy class / exact action:** W1-EC-08 / `tia.tool.invoke`  
**Technical source:** `FoundationRegistryToolAuditSink` and `ToolBroker`  
**Status:** PROPOSAL FOR D04 / D02 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED  
**Authority boundary:** D04 records/provenance remit only; this proposal does not amend D05, D02, the Foundation schema, or runtime behavior.

## 1. Purpose and scope

This proposal resolves the D04 source-record minimization question identified in the FND-061 source characterization: whether the current Foundation `AuditEvent.reason` should carry `task_id`, `tool_id`, `idempotency_key`, `payload_digest`, optional `approval_ref`, and optional `attempt_id`.

The proposal concerns the original Foundation source record for the already bounded EC-08 action `tia.tool.invoke`. It does not concern the separate Group Tool witness stream, its metadata-linkage fingerprint, provider/model usage accounting (EC-09), TIA application commercial events, or the operational incident/exception channel.

D04's existing EC-05–EC-11 and cross-class reviews accept metadata minimization, stable source identity, exact actor/resource/scope provenance, justified correlation, distinct source streams, and UNKNOWN / NOT_PROVABLE for incomplete evidence. They do not approve source-reason contents, sensitivity labels, retention, historical-read/export permissions, or a technical schema. This proposal applies those accepted records principles to one source row; it does not close those lifecycle dependencies.

## 2. Source facts inspected

At the current source baseline:

1. `ToolBroker.invoke` validates `idempotency_key` as non-empty text with a maximum length of 256 characters.
2. The broker computes `payload_digest` as lowercase hexadecimal SHA-256 over canonical JSON payload bytes. The current digest value is 64 hexadecimal characters without a `sha256:` prefix.
3. The broker supplies `task_id`, `correlation_id`, exact typed Foundation `Scope`, `tool_id`, `idempotency_key`, optional `approval_ref`, optional `attempt_id`, and an actor value to the audit sink.
4. The broker's audit actor is `context.worker_id or context.role.role_id`. Policy-bound worker identity has a worker-to-authenticated-employee equality check in the authorizer path; role-only mode records a role label, not a human employee/principal identity. The actor namespace remains a D05 / Architecture-Security blocker.
5. `approval_ref` is verified before a tool with `EXTERNAL_SIDE_EFFECT` is invoked. A reference is rejected for other effect classes. It is optional at the sink boundary.
6. `attempt_id` is supplied for policy-bound worker execution and is absent for the role-only/unbound path.
7. `FoundationRegistryToolAuditSink` writes task ID again as `AuditEvent.resource_id`, and also duplicates it in the free-form `reason`. It embeds the other five values in `reason`, separated by semicolons.
8. The sink currently checks non-empty strings (and non-empty optional references) but imposes no per-field maximum length, closed identifier syntax, control-character rejection, digest-format validation, or aggregate `reason` length limit. The sink's validation is not an authorization or provenance check.
9. The Foundation `AuditEvent` has typed fields for event ID, actor ID, action, resource type, resource ID, scope key, outcome, reason, occurrence time and correlation ID. The current `RegistryRepository.append_audit` returns `None`; the sink creates a fresh random event ID for each call.
10. Focused tests cover ordinary mapping, optional attempt metadata, one SQLite close/reopen path, typed Scope rejection and a bounded raw-payload sentinel assertion. They do not test overlong or control-character values, malformed digests, unexpected reference forms, or arbitrary text injected through identifiers.

These facts establish source behavior only. They do not establish a production repository, production credential issuer, durable audit anchor, complete history, or production field formats.

## 3. Field-by-field proposal

| Field | Current source location / provenance | D04 minimization disposition proposed | Necessity and reason |
|---|---|---|---|
| `task_id` | Trusted task object in `AgentExecutionContext.task`; Foundation `resource_id` already equals task ID | **RETAIN ONCE as typed `resource_id`; REMOVE from `reason`** | Required to identify the audited task resource. Repeating it in reason adds no distinct provenance and increases duplication. |
| `tool_id` | Registered `ToolSpec` / selected registry key passed to broker | **RETAIN**, but only as a canonical registered tool identifier | Needed to distinguish which registered tool was invoked within the task. Do not accept a free-form or payload-supplied display string. Whether contract-version identifiers belong here is a D02 identity decision; current ledger `tool_ref` includes input/output contract IDs, but sink `tool_id` does not. |
| `idempotency_key` | Caller argument to `ToolBroker.invoke`; validated non-empty and length ≤256; bound by invocation ledger to task, tool contract, scope and payload digest | **RETAIN CONDITIONALLY** as an opaque, non-semantic operation reference, only if D02 confirms it is required for audit-to-ledger reconciliation | Useful to distinguish/reconcile logical invocation attempts and prevent ambiguity. It is not the Foundation event ID and must not be represented as such. Reject free-form, personal, commercial or secret-bearing values. If D02 provides an equally reliable typed operation reference elsewhere, remove the duplicate reason field. |
| `payload_digest` | Computed inside ToolBroker from canonical JSON payload using SHA-256 | **RETAIN CONDITIONALLY** as a digest reference; never retain payload bytes | Provides a minimized binding to the submitted payload for approval/replay/reconciliation analysis. The digest is not proof of payload confidentiality or a complete event integrity hash. D02 must confirm the digest's canonicalization/version and exact use before acceptance. |
| `approval_ref` | Optional caller-supplied reference, checked by injected `ToolApprovalVerifier` for external-side-effect tools against task, action, scope and payload digest | **RETAIN ONLY WHEN PRESENT AND SUCCESSFULLY VERIFIED; otherwise ABSENT** | Establishes a link to EC-03 approval evidence for an approved external-side-effect invocation. Do not encode an empty `approval_ref=` field. The reference must resolve to the authoritative approval record; it is not itself proof of approval. |
| `attempt_id` | Task lease / worker claim for policy-bound execution; absent in role-only mode | **RETAIN WHEN PRESENT**, subject to D05 actor/attempt semantics and D02's invocation/attempt identity model | Distinguishes one worker attempt from the logical invocation and supports provenance/reconciliation. It must not be synthesized for role-only execution or conflated with event ID, task ID or idempotency key. |

### 3.1 Recommended source-record shape

The preferred future design is a closed, versioned metadata envelope rather than a concatenated free-form `reason` string:

- Typed Foundation fields remain authoritative for event ID, actor, action, resource type/resource ID, scope key, outcome, occurrence time and correlation ID.
- Task identity is represented once by `resource_id`.
- The additional invocation references are limited to the approved subset of `tool_id`, `idempotency_key`, `payload_digest`, verified `approval_ref`, and `attempt_id`.
- Each value has an explicit field name, versioned syntax and individual byte/character limit.
- Absent optional fields are omitted, not represented by empty strings.
- No free-form text, arbitrary reason, raw payload, serialized task, provider response, exception, stack trace, credential, secret alias, or approval evidence content is added.
- The source record remains distinct from the invocation ledger and EC-03 ApprovalRecord; references correlate records but do not merge them.

This is a design recommendation only. It does not authorize a Foundation AuditEvent schema/API change or a new metadata column.

## 4. Length and syntax assessment

### 4.1 What is currently source-enforced

| Value | Current source-enforced bound / format | Gap |
|---|---|---|
| `idempotency_key` | Non-empty string; maximum 256 characters in ToolBroker | No closed syntax/character set is enforced at this boundary. |
| `payload_digest` | Produced by ToolBroker as 64 lowercase hexadecimal SHA-256 characters | Sink accepts any non-empty string; it does not validate the digest format or algorithm/version. |
| `task_id` | Non-empty string at sink | No maximum, closed syntax or control-character rule established by the inspected sink. |
| `tool_id` | ToolSpec requires non-empty string | No maximum or closed identifier syntax established by the inspected ToolSpec/sink. |
| `approval_ref` | Optional; if present, non-empty string at sink and verified by approval verifier in the external-effect path | No maximum or reference grammar established at the inspected sink. |
| `attempt_id` | Optional; if present, non-empty string at sink | No maximum or closed syntax established by the inspected sink. |
| `correlation_id` | Non-empty string at sink; stored in typed Foundation correlation field, not reason | No maximum or closed syntax established by the inspected sink. |
| `actor_id` / scope IDs | Non-empty actor string plus typed Foundation Scope; scope key derived from typed IDs | Actor-kind trust and source identifier formats remain separate D05 / Architecture-Security matters; no general maximum was established in this sink. |

### 4.2 D04 recommendation on bounds

D04 should require explicit finite limits and closed syntax before the source record is accepted, but should **not invent final numeric limits from the current evidence**. The repository does not establish authoritative maximum lengths or canonical grammars for task IDs, tool IDs, approval references, attempt IDs, correlation IDs, actor IDs or scope IDs. A guessed cap could reject valid existing identifiers or silently truncate provenance.

D02 should inventory the authoritative producer/model constraints and propose a versioned field specification with:
- maximum UTF-8 byte length (not only Python character count);
- a closed ASCII or otherwise explicitly specified character grammar;
- rejection of C0/C1 control characters, separators that could alter serialization, whitespace padding and embedded newlines;
- normalization rules (prefer rejection over lossy normalization);
- exact digest algorithm and canonical lowercase-hex representation;
- aggregate serialized-record/reason size ceiling;
- compatibility/versioning and migration behavior for existing identifiers.

The only presently evidenced numeric bound in this row is the broker's 256-character maximum for `idempotency_key`. The digest's 64-hex form is evidenced as the broker's current output, not as a sink-enforced contract. These must not be generalized to the other fields.

## 5. Source of truth, sensitivity and trust boundaries

| Value | Source of truth / trust boundary | Records sensitivity and handling |
|---|---|---|
| Task ID | Task store / immutable task context; exact scope comes from task context and is checked by Foundation authorizer | Operational identifier. Keep in resource_id once; do not treat it as actor authentication or scope approval. |
| Tool ID | Immutable registered ToolSpec and ToolRegistry lookup | Operational capability/implementation metadata. Allow only registered canonical IDs; no user display text. |
| Idempotency key | Invocation request plus durable TIA invocation-ledger claim; bound there to task/tool-ref/scope/digest | Operational correlation identifier. Treat as potentially linkable metadata; no semantic/free-form data. Preserve only if reconciliation requires it. |
| Payload digest | ToolBroker canonicalization and hash computation | Derived metadata, not payload. May reveal equality/linkability of repeated payloads; restrict use and do not claim it is anonymous or secret-safe in every threat model. |
| Approval reference | Authoritative EC-03 approval record, resolved by the verifier | Governance reference. Include only after successful exact task/action/scope/digest verification; no approval text/evidence bytes. |
| Attempt ID | Task lease/claim source | Operational execution reference. Preserve only when supplied by the governed worker lease; do not fabricate. |
| Actor ID | ToolBroker selection of worker ID or role ID; authentication/provenance supplied by Foundation authorizer path | Trust unresolved for role-only mode and not yet integrated through persisted sink. Do not label role_id as a human identity. Actor-field acceptance is not settled by this D04 minimization proposal. |
| Scope | Typed Foundation Scope from task context, checked through Foundation authorization path | Exact organizational resource boundary. Do not replace with caller-supplied free text or infer missing scope. |

D04 accepts the records objective of preserving justified actor/resource/scope provenance, but the current source does not prove that every string reaching the sink has authenticated provenance. Field minimization is not a substitute for D05 actor policy, D02 identity binding, or Architecture/Security trust-boundary review.

## 6. Proposed reason-field policy

For the current concatenated reason format, the proposed minimum disposition is:

1. Remove `task_id` from reason because the same value is already the typed `resource_id`.
2. Do not serialize absent `approval_ref` as an empty key/value pair.
3. Retain `tool_id` only as a registered identifier.
4. Retain `idempotency_key`, `payload_digest` and `attempt_id` only to the extent D02 confirms their separate reconciliation/provenance purpose.
5. Retain `approval_ref` only when verified and linked to EC-03.
6. Reject any value that fails its approved grammar/length; never truncate, escape into a new semantic value, or silently omit a required identity.
7. Do not add reason digests, encrypted copies, alternate stores or witness copies as a workaround for source minimization.
8. Do not include raw `reason` or its digest in witness envelopes, metadata-linkage fingerprints, manifests, cursors, receipts, recovery records or cross-source proofs by default; preserve the existing bounded witness-side exclusion decision.

D02 must decide whether the eventual implementation uses a typed metadata extension, a versioned bounded reason encoding, or another source-compatible representation. D04 does not prescribe a Foundation schema.

## 7. Adversarial evidence required before acceptance

The following test cases are required across start, completed, replay, pre-provider denial and outcome-unknown audit outcomes:

- Each identifier at its maximum accepted byte length, one byte over, empty, whitespace-only and malformed encoding.
- Embedded NUL, CR, LF, tab, C0/C1 controls, semicolon/equal-sign injection, leading/trailing whitespace and Unicode confusables.
- A payload sentinel, secret sentinel, credential-like token, raw exception text, provider response, full RFQ/offer text and personal/commercial data injected independently into every candidate field.
- Malformed digest: wrong length, non-hex characters, uppercase/noncanonical form, wrong algorithm label and digest of a different canonicalization version.
- Unknown/unregistered tool ID and a tool ID whose contract/version suffix is unexpected.
- Approval reference absent for an effectful tool, unverified reference, wrong task/action/scope/digest, revoked/expired approval and a reference that points to arbitrary free text.
- Attempt ID absent in role-only mode, present in policy-bound mode, wrong attempt, stale lease and attempt/task mismatch.
- Duplicate logical invocation with same key and same content; same key with different payload/scope/tool; replay event versus original transition.
- Assert rejection occurs before append and before adapter entry where applicable; assert no truncation or lossy normalization; inspect the complete persisted Foundation event and all test logs/traceback surfaces for sentinels.
- Assert `task_id` appears only once as typed `resource_id`, optional fields are absent rather than empty, and no reason field exceeds the approved aggregate bound.

Tests must use sentinel values that cannot be confused with valid IDs and must exercise the concrete sink and repository adapter. Passing unit tests alone is not production durability or independent assurance.

## 8. Decisions and evidence still required

| Decision / evidence | Responsible review |
|---|---|
| Confirm exact field allowlist and whether idempotency/digest/attempt are separately necessary | D04 + D02 |
| Set authoritative per-field byte limits, grammars, digest version and aggregate bound from actual producers | D02; D04 records review |
| Decide typed metadata representation and source compatibility; no schema/API change before approval | D02 + Architecture |
| Decide actor kind, role-only treatment and worker/employee/principal binding | D05 + Architecture/Security |
| Prove exact task scope provenance and approval-reference resolution | D02 + Architecture/Security |
| Define retention, classification, named owner/steward/custodian, historical-read/export and access-history policy | D04 + D05/Legal-Governance + Owner as reserved |
| Prove append identity, typed COMMITTED/REJECTED/UNKNOWN acknowledgement, exact-event read-back and fault recovery | D02 + Architecture/Security |
| Complete independent review of redaction, failure domains and recovery | AD-040, independently appointed |

## 9. Proposed D04 disposition and non-authorization

**Proposed disposition:** ACCEPT-WITH-CONDITIONS for the EC-08 `tia.tool.invoke` records/provenance minimization objective only, subject to the following:
- `task_id` remains once in typed `resource_id`, not duplicated in `reason`;
- only the minimum justified invocation references remain eligible for the source record;
- approval references are present only when verified;
- optional attempt references are preserved only when supplied by the governed lease;
- all fields receive authoritative bounded syntax/length rules before implementation;
- no raw payload, secret, provider response, exception text or unnecessary commercial/personal content is retained;
- source, ledger, approval and witness records remain distinct and correlated only through trusted references.

This proposed disposition does not accept the exact field schema, final numeric limits, sensitivity label, retention, legal hold, deletion, archival provider, historical-read/export permission, production repository, event identity, append acknowledgement, cross-source bridge, runtime API/schema, or production activation. It does not close FND-061, D02, D05 actor binding, Architecture/Security blockers, AD-040 or W1/#521.

**Status remains PROPOSAL — NOT ACCEPTED.** No application source, test, schema, API, permission, credential, provider, key, retention/export setting, deployment or production configuration is changed by this document.
