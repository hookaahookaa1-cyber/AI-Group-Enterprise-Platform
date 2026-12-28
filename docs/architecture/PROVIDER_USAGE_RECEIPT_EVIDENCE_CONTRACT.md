# Provider Usage Receipt and Evidence Verification Contract

**Status:** Provider-neutral engineering contract for Phase 6 productionization  
**Related:** Issue #455; `ai_group_platform.usage`; `ai_group_platform.provider_execution`; `PHASE6_PROVIDER_USAGE_GUARD_NOTES.md`  
**Decision boundary:** This contract defines platform requirements. It does not select a provider, prescribe a vendor-specific signature scheme, configure an adapter, or authorize paid usage.

## 1. Purpose and current implementation boundary

The reference usage guard reserves quota before a provider operation and settles a reservation from explicit metering inputs. The provider executor retains a reservation when the operation or metering outcome is ambiguous. These are useful accounting safeguards.

They do not, by themselves, prove that metering values came from the named provider or that a provider receipt is authentic. In the current reference implementation:

- `GovernedProviderExecutor` receives a caller-supplied `usage_meter` callback returning units and cost.
- `SQLiteProviderUsageGuard.settle` receives `actual_units`, `actual_cost` and settlement time as arguments.
- Neither boundary currently accepts and verifies a provider-authenticated receipt envelope.
- The SQLite usage ledger and fake-adapter tests are reference implementations, not production provider accounting.

A typed object, adapter return value, HTTPS response, receipt ID, or locally computed digest is not cryptographic proof of provider origin. A digest binds bytes; it does not establish who supplied them.

## 2. Platform-owned normalized evidence envelope

Every provider settlement eligible for production acceptance MUST be based on a versioned, platform-owned normalized evidence envelope. Provider-specific raw receipt formats remain inside the provider adapter and its verifier.

The normalized envelope MUST bind, at minimum:

| Field | Required meaning |
|---|---|
| `evidence_schema_version` | Positive, explicitly supported platform evidence schema version. |
| `provider_id` and `provider_adapter_version` | Exact registered provider identity and adapter implementation version. |
| `service_id` | Exact provider service/model/API capability covered by the reservation. |
| `business_id` and `policy_id` | Exact Business and usage policy scope. |
| `reservation_id` and `idempotency_key` | The unique pre-call reservation and stable operation identity. |
| `provider_request_id` | Provider-issued request/operation identity, where available; absence must be explicit and policy-governed. |
| `provider_receipt_id` | Provider-issued receipt/usage-record identity, where available; absence must be explicit and policy-governed. |
| `usage_units` and `unit_type` | Non-negative integer quantity and its unambiguous unit (for example, requests, tokens, bytes, or seconds). |
| `amount` / legacy `actual_cost`, `cost_basis` and `currency` | Exact decimal amount, explicit basis (`PROVIDER_REPORTED`, `PROVIDER_ESTIMATE`, `FIXED_RATE_ESTIMATE`, `ZERO_COST`, or legacy `UNKNOWN`) and ISO-style currency; no float conversion or inferred FX. An estimate MUST NOT be presented as a final provider charge or invoice amount. |
| `occurred_at` and `observed_at` | Provider event time and platform observation time, both timezone-aware; preserve clock-source semantics. |
| `request_digest` and `response_digest` | Digests binding the governed request and the permitted response/evidence representation, using a declared canonicalization and hash version. |
| `provider_evidence_digest` | Digest of the exact provider evidence bytes or canonical provider record verified by the adapter. |
| `authenticity_method` and `verification_reference` | Named verification method and durable reference to the verification result/key or trust configuration version, without exposing secrets. |
| `evidence_status` | Explicit verified, rejected, unavailable, or unresolved state; only verified evidence can support normal settlement. |

The envelope MUST also preserve the provider's original unit semantics and any rounding, aggregation, billing-period, minimum-charge, or adjustment rules relevant to interpreting the record. The cost basis is immutable provenance: a later invoice or authoritative account usage record is a separate evidence event and MUST NOT silently overwrite the request-time estimate. Aggregate billing records may be allocated to individual requests only under a documented deterministic allocation rule; otherwise the request-level final amount remains unknown. The adapter MUST NOT silently normalize materially different units or currencies.

Fields unavailable from a provider must not be fabricated. The provider-specific acceptance profile must state whether each field is mandatory, optional, or supported only through a separate reconciliation source. A missing mandatory binding blocks settlement.

## 3. Authenticity and provenance verification

Each provider adapter MUST use a provider-specific trust profile approved before production use. The profile MUST identify:

- The authoritative provider source for usage evidence (for example, a signed receipt, signed webhook, authenticated usage API, or provider-issued billing export).
- The actual authenticity mechanism and verification procedure, including trust roots/key lifecycle where signatures or attestations are available.
- How the verified evidence is bound to provider identity, service, request, reservation/idempotency identity, usage units, cost and currency.
- How key rotation, revocation, certificate expiry, provider account changes, and verification outages are handled.
- Which evidence is authoritative when request-time metering and later billing records differ.
- The permitted freshness window, late-arriving records, corrections, refunds, credits and duplicate/aggregated records.

A local hash, TLS transport alone, a typed adapter model, an adapter assertion, or a receipt-shaped JSON response MUST NOT be described as cryptographic provider authentication.

If the provider does not offer a verifiable signed receipt, the design MUST explicitly document the alternative source of truth (such as an authenticated provider usage/billing API or independently obtained billing export), its account-level authentication, integrity controls, access separation, retrieval audit, and reconciliation procedure. That alternative must be reviewed and approved for the exact provider/service before it can be treated as trusted evidence. The absence of a provider signature must remain visible; it must not be disguised as a signed receipt.

The platform MUST retain enough payload-free verification metadata to independently explain why evidence was accepted or rejected: verifier/profile version, evidence digest, key/trust reference, verification timestamp, result code, provider/account/service binding, and reviewer or automation identity. Do not retain API keys, secret material, or unnecessary raw provider payloads in the audit trail.

## 4. Reservation binding and settlement rules

The evidence verifier MUST check all of the following before the usage ledger can settle:

1. The reservation exists, is still eligible for settlement, and belongs to the exact Business and policy.
2. Provider ID, adapter version, service ID, currency, unit type and policy window match the reserved operation.
3. Request/idempotency identities match the operation that was actually attempted; evidence cannot be replayed against another reservation.
4. Provider request and receipt identities are consistent with the provider trust profile and have not already been consumed in a conflicting settlement.
5. Request/response/evidence digests match the governed operation and the exact evidence being verified.
6. Units and cost are valid, non-negative, exact-decimal values with explicit currency and documented unit semantics.
7. Evidence authenticity, provenance, freshness and account scope have passed the provider-specific verifier.
8. The settlement is within the reservation ceiling and approved policy. An overrun MUST enter the existing reconciliation/Owner-governed path; it must not be silently clipped or accepted.
9. The evidence schema, provider profile, adapter and policy versions are supported and not revoked.

Settlement and evidence-consumption recording MUST have atomic or explicitly equivalent idempotent semantics. A crash between evidence verification and ledger update must not permit the same receipt to be applied twice or allow a different receipt to replace the original silently.

A receipt may cover multiple requests or an aggregate billing interval only if the provider profile defines deterministic allocation and the platform can prove that each allocated amount is accounted for exactly once. Otherwise, the aggregate remains a reconciliation case and cannot be arbitrarily apportioned.

## 5. Unknown outcomes, retries and reconciliation

A timeout, connection reset, process crash, malformed response, or lost acknowledgement does not prove that the provider did not execute the operation.

Required behavior:

- Keep the original reservation and idempotency identity while the provider outcome is unknown.
- Do not automatically repeat a potentially billable operation unless the provider's documented idempotency contract and the exact same idempotency key make replay safe.
- Query/reconcile using the same provider request identity and reservation; do not mint a new operation identity to hide uncertainty.
- Distinguish operation outcome from accounting-evidence availability: provider success with missing metering evidence is not a zero-cost success.
- Preserve late, duplicate, corrected, reversed, and conflicting receipts as separate evidence events linked to the original reservation.
- Never overwrite accepted evidence silently. Corrections require an append-only adjustment/reconciliation record with a reason and authority trail.
- Keep unresolved usage reserved or otherwise conservatively accounted for until a governed resolution determines the final treatment.

Required terminal/operational states must distinguish at least: RESERVED, OUTCOME_UNKNOWN, EVIDENCE_PENDING, EVIDENCE_VERIFIED, SETTLED, RECONCILIATION_REQUIRED, REJECTED, and RELEASED. Implementations may use different internal enums only if their transitions and audit semantics are equivalent and documented.

Release is permitted only when trusted evidence or a provider-specific authoritative status proves non-execution, or a separately authorized operator resolution establishes a safe release. A local timeout or adapter exception alone is insufficient.

## 6. Replay, duplicate and conflict protection

The production design MUST define uniqueness and idempotency across at least:

- `(provider_id, provider_account_scope, provider_receipt_id)`, when receipt IDs are provided;
- `(provider_id, provider_account_scope, provider_request_id)`, when request IDs are provided;
- `(business_id, reservation_id)`;
- the stable platform idempotency key and evidence digest.

The same exact evidence replayed for the same reservation must return the same outcome without double-counting. The same provider receipt bound to a different reservation, Business, service, currency, or amount must fail closed and create a security/reconciliation signal. A corrected provider record must be distinguishable from a duplicate and must preserve the prior record and correction relationship.

Tests MUST include concurrent receipt submission and replay, same receipt/different reservation, same reservation/different receipt, altered amount/currency/units/digest, stale or revoked trust material, and duplicate late-arriving billing exports.

## 7. Separation of duties and audit

Provider evidence verification, usage settlement, overrun review and final Owner decisions are distinct responsibilities.

- Adapter code may collect and normalize evidence but cannot grant itself Foundation permission or approve an overrun.
- The verifier may establish evidence authenticity but cannot widen the usage policy or approve spend beyond its ceiling.
- A reconciliation executor may assemble and submit evidence but cannot independently review and finally approve its own case.
- Owner-only approval and required independent review remain governed by Foundation authority.
- Every evidence acceptance, rejection, correction, unresolved outcome, release and settlement must emit payload-free audit metadata linked to the Business, task, reservation, provider profile, evidence digest and approval/case references.

Failure of the verifier, trust source, Foundation authority, or required audit path MUST fail closed for new paid execution and settlement actions that depend on it. Do not fall back to trusting caller-supplied meter values.

## 8. Production conformance and acceptance evidence

A provider/service profile is not accepted until evidence demonstrates:

1. Authenticity verification using the actual provider mechanism or explicitly approved alternative source, not only a fake adapter.
2. Exact binding of provider, service, account scope, reservation, request/receipt IDs, units, cost, currency and digests.
3. Signature/key rotation, revocation, expiry, malformed evidence and trust-source outage behavior where applicable.
4. Replay, duplicate, correction, concurrency and cross-Business isolation tests.
5. Unknown provider outcome, timeout, lost response, late receipt and safe retry/reconciliation tests.
6. Crash/restart at each boundary between provider invocation, evidence retrieval, verification, ledger settlement and audit append.
7. Atomicity or equivalent idempotency across evidence consumption, usage ledger and reconciliation/audit records.
8. Overrun and conflicting-billing cases remain blocked pending the correct independent review and Owner decision.
9. Monitoring for missing receipts, stale evidence, unresolved reservations, duplicate IDs, verifier failures, billing variance and reconciliation age.
10. Independent operational/security review, restore evidence, runbooks and explicit Owner approval for the provider-specific trust profile and any live activation.

Deterministic fake adapters are useful for protocol and failure-state tests, but cannot satisfy provider authenticity, live account isolation, billing correctness or production operational acceptance.

## 9. Explicit non-authorization

This contract does not select a provider or account, choose a signature scheme for a specific vendor, create credentials, grant permissions, authorize paid usage, make a financial commitment, transfer confidential data, deploy an adapter, or authorize production cutover. Those actions remain subject to existing governance and explicit Owner approval.

## 10. Phase 6 completion record

For each approved provider/service profile, record the provider and account scope, adapter/profile/evidence schema versions, authoritative evidence source, authenticity method and trust-root lifecycle, approved cost/unit semantics, test and restore evidence, security review, monitoring/runbook owners, residual risks, and explicit approver/date. Until this evidence exists, provider usage receipt trust remains an open Issue #455 blocker.
