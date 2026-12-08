# D05 / D04 / D02 Delegated Decisions — Foundation Witness Metadata and Scope Resolution

> **Reaffirmation under DEC-AUTH-002 (2026-12-08):** These bounded D05/D04/D02 guardrails remain the current internal design baseline. This reaffirmation authorizes continued contract drafting and exact source mapping only. It does not approve any producer/action witness coverage, a runtime scope resolver, a new service/database/API, provider, trust root, credential/key custody, retention, production read/export, deployment or phase acceptance.

**Original decision date:** 2026-12-07  
**Reaffirmed:** 2026-12-08 under DEC-AUTH-002  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; delegated D05/D04/D02 internal decision within existing D01–D09 mandates and approved architecture boundaries; DEC-W1-001; DEC-GROUP-003  
**Status:** APPROVED BOUNDED POLICY / DESIGN GUARDRAILS — reaffirmed 2026-12-08; contract drafting only, no runtime implementation or production authority  
**Related:** Issue #521; Draft PR #1067; D02 proposal §3 and §4; Architecture/Security disposition; D05-W1-SOURCE-PORT-002; DEC-W1-GAP06-001; DEC-W1-SEC06-001; DEC-W1-GAP07-001

## 1. Decision summary

This record closes two narrow policy/design questions for continued contract drafting. It does not approve any Foundation producer/action for witness coverage, and it does not authorize a scope resolver implementation.

1. **D05/D04 metadata decision:** raw `reason` and its digest are excluded from any Foundation-to-witness envelope, mapping fingerprint, manifest, cursor, receipt, recovery record or cross-source proof by default. The permitted witness mapping may bind only a bounded allowlist of non-payload metadata explicitly enumerated in §2. The resulting digest is a **metadata-linkage fingerprint**, not a full-record integrity digest and not proof that the excluded `reason` field was unchanged.
2. **D02 scope-resolution decision:** the Foundation `scope_key` remains opaque source data. No parsing, splitting, prefix matching, normalization, inference or fallback to a broader Group/Company/Business scope is permitted. A future adapter must resolve it through an authoritative, versioned, exact-match mapping and prove that the resolved scope equals the caller's authorized scope. Missing, ambiguous, stale, conflicting or unavailable resolution fails closed as UNKNOWN / NOT_PROVABLE or CONFLICT as applicable.
3. **D05 coverage hold:** no Foundation producer/action pair is approved for witness mapping by this record. A separate exact producer/action/policy schedule is still required.

## 2. D05 / D04 — permitted witness metadata and excluded fields

### 2.1 Permitted metadata allowlist for proposal design

Subject to an exact D05-approved producer/action schedule and exact-scope authorization, the candidate metadata-linkage preimage may contain only:

- stable source-system identifier assigned by a future versioned adapter contract;
- existing immutable Foundation `event_id`;
- exact original `action` string;
- exact original `resource_type` string;
- exact original `resource_id` only where the source/action schedule explicitly approves it as necessary and non-sensitive;
- exact original opaque `scope_key` as a source reference, without interpreting it;
- bounded `outcome` value;
- `occurred_at` exactly as stored, without normalization or correction;
- `correlation_id` only as a linkage reference and only where approved by the source/action schedule;
- source schema/mapping version and canonicalization version supplied by the adapter contract.

The actor reference `actor_id` is **not automatically included**. D05 must explicitly justify it for each producer/action, and D04 must confirm minimization. If not explicitly included, it remains absent from the witness envelope and preimage.

The optional `resource_id` and `correlation_id` are also omitted unless the exact schedule approves them. The minimum default preimage is therefore source system, event ID, action, resource type, opaque scope reference, outcome, stored timestamp and canonicalization/mapping versions.

### 2.2 Prohibited by default

The following are excluded from the witness envelope and linkage fingerprint:

- raw `reason`, its digest, encrypted copy, tokenized copy or derived summary;
- raw task/source payload, provider response body, document content or free text;
- credentials, secret values, secret aliases, key material or authorization tokens;
- unbounded personal data or unnecessary actor/subject identifiers;
- fields not present in the exact versioned D05 allowlist.

No attempt may be made to reconstruct or infer the excluded `reason` from another field.

### 2.3 Meaning and limits of the fingerprint

The digest over §2.1 is named **Foundation Witness Metadata-Linkage Fingerprint**. It binds only the exact allowlisted metadata and the declared canonicalization/mapping version.

It MUST NOT be called a full source-record digest, full-event digest or proof of full Foundation record immutability. It does not detect a change confined to excluded `reason` or any other excluded field. The Foundation repository remains authoritative for the original record and its native integrity guarantees.

If a consumer needs proof that excluded fields have not changed, this decision does not provide it. That requirement must return to D05/D04 and the Owner for a privacy/security decision; no digest, encryption, access expansion or alternate storage of `reason` is inferred.

### 2.4 Corrections and source conflicts

- The original Foundation event is never rewritten by the witness mapping.
- Same source-system ID + event ID + same allowlisted metadata fingerprint resolves to the same mapping identity.
- Same source identity + changed allowlisted metadata fingerprint is CONFLICT / QUARANTINE.
- A change only to an excluded field cannot be detected by this witness fingerprint and must not be reported as detected or disproven.
- Source-local correction semantics remain governed by the Foundation source contract; the witness mapping does not repair or replace it.

## 3. D05 — exact coverage schedule remains a separate gate

This decision does not approve any Foundation event family or producer/action pair. Before any event is witness-required, a separate versioned D05 schedule must specify:

1. exact producer family and concrete call site;
2. exact action and resource-type values;
3. source-of-record and whether the event is Foundation-only, witness-required or excluded;
4. allowed success, denial, failure, replay and unknown outcomes;
5. exact scope semantics and authoritative resolver identifier/version;
6. exact allowlisted metadata fields from §2.1, including whether actor/resource/correlation references are necessary;
7. witness and recovery obligations and the acknowledgement boundary;
8. retention/range limitations and permitted read/export purposes, under existing D04/Owner gates.

No wildcard, inferred producer, neighboring EC class or existing 11-port decision grants coverage. D05-W1-SOURCE-PORT-002 remains limited to the exact 11 injected Protocol ports and does not classify the Foundation AuditEvent catalogue.

## 4. D02 — authoritative opaque-scope resolution contract

### 4.1 Required resolver properties

A future resolver must:

- accept the exact source-system ID, exact original `scope_key`, source mapping version and requested governed scope;
- resolve only through an authoritative, versioned mapping whose ownership and update authority are defined;
- return one exact canonical scope tuple (Group and, where applicable, Company and Business) plus mapping ID/version and validity status;
- prove exact equality with the caller's independently authorized requested scope;
- distinguish a valid mapping to a narrower scope from a broader or sibling scope;
- be deterministic for a given mapping version and preserve historical mapping versions for evidence verification;
- be read-authorized and audited independently from the Foundation event read;
- fail closed on missing, multiple, ambiguous, expired, revoked, conflicting, malformed or unavailable mapping.

This is a logical contract requirement. It does not prescribe a new database, table, service, API, identifier grammar or organization hierarchy.

### 4.2 Prohibited resolution behavior

A resolver must not:

- split `scope_key` on punctuation or assume a delimiter/encoding;
- use prefix, substring, case-folded or fuzzy matching;
- infer Company/Business from a Group ID or actor/resource identifier;
- default to Group-wide access when Company/Business resolution fails;
- accept caller-provided scope as proof of the source scope;
- use a stale cached mapping after revocation/expiry without an explicit approved validity rule;
- silently choose one of multiple matches.

### 4.3 Result semantics

| Resolver result | Meaning | Required consumer behavior |
|---|---|---|
| `RESOLVED_EXACT` | One authoritative mapping; exact scope equals requested authorized scope | May proceed within this exact source/action policy |
| `RESOLVED_NARROWER` | Mapping resolves to a narrower scope than requested | Reject or require a separately authorized exact narrower request; never widen |
| `OUT_OF_SCOPE` | Mapping resolves to another Group/Company/Business | Deny; do not disclose record metadata |
| `UNKNOWN / NOT_PROVABLE` | Missing, unavailable, expired, revoked or unresolved mapping | Preserve uncertainty; no witness append or completeness claim |
| `CONFLICT` | Multiple mappings, contradictory versions or immutable mapping disagreement | Quarantine and raise integrity/security incident |

### 4.4 Authorization

The resolver result does not grant access. The caller must independently be authorized for the exact resolved Group/Company/Business, action and purpose. Authorization is revalidated at Foundation, resolver, witness and recovery-source boundaries. A witness receipt or cursor never acts as an authorization token.

## 5. D02 / Architecture / Security follow-up

The following remain required before a versioned runtime contract can be proposed:

- identify the authoritative owner/source of scope mappings already present in the platform; do not create a parallel authority;
- determine mapping lifecycle, revocation and historical verification semantics;
- define exact stable source-system identifier and canonical metadata serialization;
- define stream namespace/partition only after the exact source/action schedule and scope resolver are established;
- retain the existing separation between Foundation source record, Group Tool witness history, and recovery-source metadata;
- include adversarial tests for ambiguous mapping, scope widening, revocation, stale cache, cross-scope cursor reuse and same event ID/different allowlisted fingerprint.

Architecture/Security acceptance of these guardrails does not approve a provider, trust root, key custody, production topology or runtime API. Any material change in trust boundary or organization scope remains Owner-reserved.

## 6. Decision effects and non-authorization

**Approved for continued contract drafting:**

- exclude `reason` and its digest from Foundation witness mapping by default;
- call any digest over the allowlist a metadata-linkage fingerprint only;
- preserve Foundation as authority for its full original event record;
- treat `scope_key` as opaque and require authoritative exact-match resolution;
- fail closed for unresolved/ambiguous/out-of-scope scope mappings;
- require a separate exact D05 producer/action schedule before witness coverage.

As of 2026-12-08, D05-W1-ROW-001 supplies that separate policy schedule for 77 direct AuditEvent constructor rows only. It does not establish exhaustive source coverage or live witness implementation; helper/indirect callers and all runtime implementation gates remain open.

**Not approved:**

- any Foundation producer/action witness inclusion;
- any new scope mapping source, database, service, API or implementation;
- any event schema, migration, stream ID, provider, credential, key or trust-root choice;
- retention duration, legal hold, deletion, archive, historical export or production read permission;
- replay, restore, deployment, production activation or phase acceptance.

GAP-06 and GAP-07 remain OPEN pending exact coverage schedule, scope authority evidence, concrete source adapter contracts and conformance evidence. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.
