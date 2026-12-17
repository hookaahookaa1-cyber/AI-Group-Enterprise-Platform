# D04-W1-TIA-REQUEST-001 — TIA Trade Request Create Idempotency-Key and Record-Minimization Disposition

**Decision date:** 17 December 2026  
**Department:** D04 Learning, Development & Knowledge Management  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — `tia.request.create` API idempotency metadata only  
**Related:** `REPOSITORY_CONCURRENCY_IDEMPOTENCY_CONTRACT.md`; D04-W1-EC08-002; W1/#521; `TIAApplication.create_trade_request_as`

## 1. Source evidence and problem

The current `POST /api/v1/tia/requests` route generates a fresh `REQ-` identifier for every submission and has no idempotency header. `TradeRequestRepository` uses `request_id` as its immutable primary key; a duplicate raises `TradeRequestAlreadyExists`. The shared repository contract explicitly states that idempotency is operation-specific and that a duplicate domain ID is not automatically a replayable command receipt.

Consequently, after a successful commit with a lost HTTP response, a client retry without a stable key can create a second TradeRequest. This disposition defines a bounded, opt-in retry-safe path for this one operation. It does not make idempotency global or change other repositories' key scopes.

## 2. Accepted operation-specific scope

For the optional `Idempotency-Key` header on `POST /api/v1/tia/requests`:

- **Operation:** `tia.request.create`.
- **Scope S:** the authenticated employee/principal returned by Foundation plus the exact Group, Company (including NULL where applicable) and Business scope in the authorized request.
- **Key K:** the caller-supplied opaque header value.
- **Digest D:** a versioned SHA-256 digest of the canonical immutable create payload. It includes exact scope and all business input fields; it excludes generated `request_id`, creator/timestamps, lifecycle status and version.
- The stable `request_id` is derived from the versioned tuple `(S, O, K)`, using the `REQ-` prefix plus 32 uppercase hexadecimal characters (128 bits) for this deterministic path. Legacy requests without a key retain the current 16-hex random ID. The raw key is not persisted. The digest is computed transiently and is not persisted.

The same key reused by a different authenticated actor or exact scope is independent because those dimensions are part of S. Reuse in the same S/O with a different D is a hard conflict.

## 3. D04 key syntax and bounds — source-specific, not global

For this endpoint only, accept a key containing **1–256 visible ASCII characters** (bytes 0x21–0x7E). Spaces, control characters, CR/LF and non-ASCII bytes are rejected. The key is opaque operational metadata, not a secret, credential, authorization token or event identity.

This 256-character bound is selected for this specific TIA request-create header after review of the existing TIA ToolBroker idempotency-key source bound. It does **not** generalize that bound to other identifiers or repositories. No silent trimming, truncation or reinterpretation is allowed.

The API header is optional for compatibility. Requests without it retain the current legacy random-ID behavior and do not receive retry-safe idempotency guarantees. A caller that needs lost-response recovery must preserve and resend the same header value for the same logical request.

## 4. Exact replay and conflict behavior

1. Foundation re-authorizes `tia.request.create` against the current trusted identity, active grant and exact Business scope on every attempt.
2. On first acceptance, the deterministic request ID, TradeRequest insert, staged allowed-authorization receipt and `tia.request.create` action audit remain in the existing exact-connection caller-owned UoW.
3. If the same S/O/K/D is submitted again, the application reads the existing TradeRequest by deterministic ID and exact Business, verifies immutable scope/creator and recomputes D from the stored record. It returns the original request ID as an idempotent replay; it does not insert a second request or append a second `tia.request.create` action event.
4. The replay attempt still has a durable allowed Foundation authorization receipt. In the staged path, the duplicate-key insert is isolated in a nested savepoint inside the existing caller-owned UoW. Rolling back that savepoint preserves the staged authorization receipt in the outer UoW while the application verifies the existing request's exact scope, creator and payload. In the non-staged reference path, authorization remains on the existing committed standalone path before replay reconciliation.
5. The first response remains HTTP 201 with the normal request representation and `idempotent_replay=false`. An exact replay returns HTTP 200 with only `request_id` and `idempotent_replay=true`; it does not disclose the stored request body.
6. Same S/O/K with a different D, or an existing record whose creator/scope cannot be reconciled, returns HTTP 409. It never silently returns success or reveals the stored body.
7. If the first transaction committed but its HTTP/commit acknowledgement was lost, retrying the same S/O/K/D resolves to the original record. If the first transaction did not commit, the retry creates the record once.

No new database column, table, command-receipt store, permission, Foundation audit action, TIA action or schema migration is introduced. The existing `request_id` primary key is the durable uniqueness anchor; exact payload comparison is required before treating a duplicate as replay.

## 5. Record minimization and audit boundary

- Do not persist or log the raw `Idempotency-Key`.
- Do not persist or add the transient payload digest to Foundation/TIA audit records.
- Retain only the derived domain `request_id` as the record identifier.
- Do not duplicate the key or digest in free-form `reason`, audit metadata, logs or response payload.
- The original `tia.request.create` action event remains authoritative for the single business creation. A retry creates no second business action event; the allowed Foundation authorization receipt records the retry authorization.
- The request ID is not an event ID, correlation proof, credential or permission.

## 6. Architecture/Security review disposition

Internal Architecture/Security decision-surrogate review accepts this bounded design with the conditions above. It is not independent assurance or a separate human approval. The replay path must remain read-only after authorization; it must not broaden STAGED eligibility. The exact Business scope, actor identity and payload fingerprint must all match before replay is returned.

The 32-hex derived request ID retains the current `REQ-` prefix while using a 128-bit digest to minimize key aliasing. Legacy no-key request IDs remain 16 hex. Any collision or unexpected uniqueness collision is fail-closed: the stored record must match S and D or the operation returns conflict. The identifier is not treated as a security secret.

## 7. Explicit non-authorization

This disposition does not authorize external outreach, RFQ dispatch, supplier/buyer communication, paid provider usage, production API/worker composition, production database deployment, Supabase changes, new permission grants, schema changes, token/secret storage or production activation. It does not close W1/#521, W0, DB2-L/#1358 or TIA Production/#455.

**Implementation target:** optional header + deterministic request ID + transient canonical digest + exact replay/conflict behavior, with SQLite API tests and PostgreSQL same-UoW lost-ack tests. No schema migration.
