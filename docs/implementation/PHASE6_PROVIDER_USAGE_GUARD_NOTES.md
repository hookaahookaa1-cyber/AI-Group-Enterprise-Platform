# Phase 6 Preparation — Provider Usage and Cost Guard

**Status:** Provider-neutral reference control implemented; not a production billing or provider integration.

## Source alignment

This increment implements a technical foundation for the Implementation Master Blueprint's provider-neutral cost policy:

- Free-tier quota monitoring and bounded usage.
- Explicit spend limits.
- No paid usage without a recorded approval reference.
- No automatic fallback from a free/quota-limited provider to a paid provider.
- Business-scoped usage attribution and idempotent reservations.
- Explicit accounting inputs; no invented provider prices or currency conversion.

## Implemented behavior

The `ai_group_platform.usage` module provides:

- Time-bounded `ProviderUsagePolicy` records scoped to one Business, provider and service.
- Unit quotas and spend limits in one explicitly declared currency.
- Paid-usage approval metadata that requires a non-empty approval reference.
- Atomic `reserve` operations with idempotency keys.
- Fail-closed denial for missing/inactive/out-of-window policies, quota overflow, budget overflow, currency mismatch, and paid usage without explicit approval.
- `settle` and `release` operations for reservations.
- Decimal-based spend accounting without float conversion.
- Business-scoped reads and usage snapshots.
- Runtime composition through `PlatformRuntime.usage_guard`.

## Safety boundaries

This is a reference persistence/control component only:

- No external provider adapter currently calls the guard.
- No provider prices, quotas, billing terms or FX rates are fetched or inferred.
- No policy is pre-seeded; an absent policy blocks reservation.
- The stored `paid_usage_approved` flag and reference are not, by themselves, proof of an authenticated Owner approval. Before production use, policy creation/activation must be wired through the Foundation trusted identity and Owner-governed approval boundary, with an auditable permission check.
- No payment method, billing account, subscription, paid fallback or provider activation is configured.
- A reservation is not proof of actual provider consumption; settlement values must come from a trusted adapter receipt or reconciled provider usage record.
- The reference `GovernedProviderExecutor` accepts a caller-supplied metering callback; this does not authenticate the callback's provenance or establish that a returned usage value came from the named provider.

## Provider receipt evidence contract

The companion [Provider Usage Receipt and Evidence Verification Contract](../architecture/PROVIDER_USAGE_RECEIPT_EVIDENCE_CONTRACT.md) specifies the platform-owned normalized evidence envelope, provider-specific authenticity/provenance verification, reservation binding, replay protection, unknown-outcome handling, correction/reconciliation semantics, separation of duties, and production conformance evidence.

This contract is a design requirement only. No provider-specific trust profile, signature verifier, authenticated billing source, adapter, credential, account, or live integration has been selected or implemented. Typed adapter data, a local digest, or an HTTPS response alone must not be treated as proof of provider-origin authenticity.

## Verification

The automated tests cover free-tier usage, paid-usage denial, explicit paid approval metadata, unit and spend limits, exact Decimal accounting, idempotency, settlement bounds, release, Business isolation, inactive/out-of-window policies, currency matching and database reopen persistence.

Passing these tests demonstrates the local reference component only. It does not close the Phase 6 Operational Acceptance gate or authorize paid services.
