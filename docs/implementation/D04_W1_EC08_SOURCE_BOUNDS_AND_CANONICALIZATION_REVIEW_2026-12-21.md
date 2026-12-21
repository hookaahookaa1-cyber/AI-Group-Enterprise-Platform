# D04-W1-EC08 — Source-Bounds and Payload-Digest Canonicalization Review

**Date:** 21 December 2026  
**Departmental owner:** D04 Learning, Development & Knowledge Management  
**Related disposition:** D04-W1-EC08-002 — ACCEPT-WITH-CONDITIONS  
**Scope:** Source evidence for the eight Owner-selected `tia.tool.invoke` semantic rows  
**Status:** ENGINEERING SOURCE REVIEW / DECISION INPUT — NOT A D04 DISPOSITION, NOT AN ACCEPTANCE, NOT IMPLEMENTATION AUTHORIZATION

## 1. Purpose and authority boundary

This review discharges a bounded source-inspection task under the existing D04 condition. It records what the current `main` source actually enforces and what it does not establish.

It does **not** change D04-W1-EC08-002, select new field limits or identifier grammars, approve retention/legal-hold/deletion/export rules, define a final immutable envelope, select a Foundation event identity, or authorize code/schema/API/runtime changes. D04 must make any records-policy disposition; D02 and Foundation/Architecture-Security retain their respective technical-contract decisions.

## 2. Exact source observations

Reviewed at `main` HEAD `149aaf32903cdfa3a3e455491ad83bdd559c09dc`:

- `src/tia/agents/tool_broker.py::ToolBroker.invoke`
- `src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink.record_attempt`
- Existing D04 disposition `D04_W1_EC08_TIA_TOOL_AUDIT_SOURCE_RECORD_MINIMIZATION_DISPOSITION_2026-12-09.md`
- Owner-selected eight-row semantic baseline in `EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md`

### 2.1 Idempotency key

The current ToolBroker rejects a non-string value, an empty/whitespace-only value, and a value for which Python `len(value) > 256`. Therefore:

- The observed maximum is **256 Python string code points**, not a proven 256-byte UTF-8 maximum.
- The sink itself does not add an independent finite bound or closed grammar.
- No source evidence in this call path establishes a safe universal grammar for task IDs, correlation IDs, approval references, attempt IDs, actor IDs, or scope components.
- The idempotency key is used by the invocation ledger and destination adapter contract; it is not the Foundation event ID.

**D04 input:** confirm whether the current 256-code-point caller bound is sufficient as the accepted source bound, or require an explicit UTF-8 byte bound at the eventual typed-envelope boundary. This review does not silently convert one into the other.

### 2.2 Payload digest

The current ToolBroker first verifies JSON compatibility with `allow_nan=False`, then computes:

- JSON object key ordering: `sort_keys=True`
- separators: `(",", ":")`
- Unicode output: `ensure_ascii=False`
- encoding: UTF-8
- digest: SHA-256
- rendered digest: lowercase hexadecimal (64 characters)

The resulting digest is used for invocation-ledger binding and exact approval verification. It is not the full immutable Foundation event, and it is not an independent proof that a provider executed.

**Version gap:** the source persists/passes the digest value but does not attach a canonicalization identifier/version to it. The implementation does not currently expose a versioned canonicalization contract to the audit sink.

**Engineering recommendation for D02/D04 review:** if the digest remains in the final envelope, introduce an explicit, immutable canonicalization identifier for the exact behavior above (candidate label: `tia-tool-payload-json-v1`) and bind the digest algorithm separately as `sha-256`. The candidate label is a proposal only; it must not be treated as accepted until D02 defines the contract and D04 accepts the retained metadata purpose. Do not change digest bytes or approval semantics as part of this documentation review.

### 2.3 Other metadata and aggregate size

The current Foundation sink checks that required strings are non-empty and validates the typed `Scope` shape. It does not enforce a closed identifier grammar, a finite per-field UTF-8 byte limit, control-character rejection, or an aggregate serialized-envelope/reason ceiling for the fields it receives.

The current legacy sink also concatenates several values into free-form `reason`; this is already identified as non-conformant with the D04 direction and must not be carried forward into a typed envelope.

No numeric limits for the other identifiers can safely be inferred from the inspected ToolBroker/sink boundary. In particular, do not copy the 256-code-point idempotency limit onto unrelated identifiers.

## 3. Proposed condition-discharge matrix

| D04 condition | Current evidence | Engineering disposition |
|---|---|---|
| Closed, versioned syntax | No complete accepted grammar is present at the sink boundary | OPEN — D04/D02 input required |
| Idempotency key bound | 1–256 Python code points in ToolBroker; no sink byte bound | Source fact established; acceptance of byte/code-point semantics remains OPEN |
| Per-field UTF-8 byte bounds | Not enforced by current sink | OPEN — derive from actual producer fields and destination storage contract |
| Control-character handling | No closed sink-level rule observed | OPEN — specify reject/allow rules per typed field; never normalize silently |
| Aggregate serialized-record bound | Not enforced by current sink | OPEN — must be derived from envelope representation and storage/API constraints |
| Payload digest format | SHA-256 lowercase hex, 64 characters | Source fact established |
| Payload canonicalization | Sorted compact JSON, UTF-8, unescaped Unicode | Source fact established; version identifier absent |
| Task ID duplication | Typed `resource_id` exists, but legacy `reason` also contains task ID | OPEN in implementation; remove duplicate in the future accepted typed mapping |
| Unrestricted free text | Legacy `reason` concatenates metadata | OPEN in implementation; final typed projection required |

## 4. Safe implementation constraints once the required authorities accept

When (and only when) D02, D04, and Foundation/Architecture-Security accept the concrete envelope:

1. Keep `task_id` once as typed `resource_id`; do not duplicate it in `reason`.
2. Retain `idempotency_key` only as a distinct ledger-reconciliation reference, not as event identity.
3. Retain `payload_digest` only with an explicit canonicalization/version identifier and its distinct approval/reconciliation purpose.
4. Keep `approval_ref` only after the exact approval verifier has returned successful verification for the exact task/action/scope/digest.
5. Keep `attempt_id` only when sourced from the governed worker lease/claim.
6. Reject malformed, over-limit, or control-character-invalid values; never truncate, trim into a different identity, or silently rewrite source values.
7. Omit absent optional references; do not serialize empty-string stand-ins.
8. Exclude raw payload, credentials, secrets/aliases, provider response, exception/stack data, approval-evidence content, and unrestricted free text.
9. Keep execution outcome separate from Foundation append disposition/receipt.
10. Preserve role-only actor attribution as UNKNOWN / NOT_PROVABLE under the existing D05 disposition.

## 5. Required decisions and accountable boundaries

- **D04:** decide the records-policy sufficiency of the source-derived bounds and conditional digest retention/version metadata; separately disposition stewardship, retention, legal hold, deletion, historical read and export.
- **D02:** define the exact typed field projection, event identity, immutable equality, digest/canonicalization contract, and source-to-envelope mapping for the selected eight rows.
- **Foundation + Architecture/Security:** accept the authoritative PostgreSQL append/read-back API, transaction ownership, exact lookup/completeness and storage-level constraints. This review does not authorize a PostgreSQL adapter or parallel audit table.
- **D01:** continue to own operational UNKNOWN/quarantine, case/queue ownership, escalation, inspection, resolution and restart recovery; this source review does not close D01.

## 6. Acceptance tests required after approval

At minimum, the future implementation must prove:

- 256-code-point idempotency key boundary and one-over rejection, plus the separately approved UTF-8 byte boundary.
- Multibyte Unicode values at and beyond every approved per-field byte limit.
- Empty, whitespace-only, malformed, and forbidden-control-character rejection without silent normalization.
- Aggregate envelope size at and beyond the approved ceiling.
- Golden vectors for the accepted canonicalization version, including key-order invariance, compact separators, Unicode UTF-8 behavior, and stable SHA-256 output.
- Digest version is persisted with the digest and cannot be omitted or mismatched.
- No raw payload/secret/provider-response/exception sentinel appears in persisted audit data.
- Task ID appears exactly once in the accepted typed projection.
- Same source event identity with changed immutable content is a conflict, not a match.
- ToolBroker execution outcomes remain distinct from Foundation append receipt dispositions.

## 7. Final status

This review narrows the D04 condition with concrete source facts but does not close it. The 256-code-point idempotency-key check and current digest algorithm are observed implementation facts, not blanket approval of all metadata bounds. The digest's canonicalization version is absent. All other identifier/UTF-8/aggregate limits remain open until derived from the exact accepted typed-envelope contract.

**No source code, tests, schema, migration, API, role, policy, credentials, provider, scheduler, deployment, or production activation changed.**
