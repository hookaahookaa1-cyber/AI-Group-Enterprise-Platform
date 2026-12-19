# TIA WP-5 EvidenceItem and ClaimAssessment Field Catalogue — Bounded Slice

**Date:** 2026-12-18  
**Work item:** Issue #1053, WP-5  
**Status:** SOURCE-RECONCILED FIELD SLICE / NOT CLASSIFIED / NOT ACCEPTED  
**Reviewed baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Scope:** `EvidenceItem`, `ClaimAssessment`, `EvidencePolarity`, `EvidenceClassification`, JSON codecs, PostgreSQL/SQLite persistence, evidence repository Protocol, commercial HTTP projections and observed TIA facade actions.

## 1. Result and boundaries

This slice distinguishes three related but separate concepts:

1. **EvidenceItem** — a source-linked observation associated with a subject and claim key.
2. **ClaimAssessment** — a reviewer-attributed classification of a claim, referencing one or more EvidenceItem IDs.
3. **VerificationCheck** — a separate counterparty verification record exposed by the verification module; it is not an EvidenceItem or ClaimAssessment.

The evidence repository persists EvidenceItem and ClaimAssessment separately. Both are caller-transaction-owned records. The inspected TIAApplication exposes an authorized add-evidence path and a counterparty evidence-list path, but no facade/API method for creating or listing ClaimAssessment was found in the bounded source review. The repository Protocol's existence does not itself create an authorized user workflow.

No field classification, purpose, audience, retention, transfer, legal-hold, field-level permission or D05 disposition is assigned here. All classifications remain **UNASSESSED**. This is a source inventory, not acceptance evidence for W1 or evidence-quality policy.

## 2. Source basis and exact blobs

| Source | Blob SHA |
|---|---|
| `src/tia/evidence/models.py` | `65114e1ed2a1fa13b7e0d1bcd4d4df06d3cdf810` |
| `src/tia/evidence/codec.py` | `9f9bf642b3571f3dfa71a68cae0fdbd78578294b` |
| `src/tia/evidence/repository.py` | `1cae67958ccb42a387813a7b5362421e59e07d57` |
| `src/tia/evidence/postgres_repository.py` | `2ded6b7987502fdd054b02b119cdb17698a711ad` |
| `src/tia/evidence/sqlite_repository.py` | `95e019a726b2fe4e640554355592a24201d93cdd` |
| `src/ai_group_api/tia_commercial.py` | `7dc5e282fc9fdec6e5faef7b2386b30735e4ad0e` |
| `src/tia/application.py` | `68d85c471f9ae22fd8ad919a4090c5cef13f9da0` |

## 3. EvidenceItem field inventory

EvidenceItem has 12 top-level dataclass attributes, including Scope.

| Domain attribute | Type / observed invariant | JSON path | PostgreSQL relational column | API create / response |
|---|---|---|---|---|
| `evidence_id` | required non-empty string | `evidence_id` | `evidence_id` (PK) | Server-generated `EVD-…`; returned |
| `scope.group_id` | required Group scope | `scope.group_id` | `group_id` | Nested scope input; response |
| `scope.company_id` | optional Company scope | `scope.company_id` | **No relational column**; JSON payload only | Nested scope input; response |
| `scope.business_id` | required exact Business scope | `scope.business_id` | `business_id` | Nested scope input; response |
| `subject_type` | required non-empty string; facade accepts only `counterparty` or `trade_request` for manual add | `subject_type` | `subject_type` | Pattern restricted to those two values in HTTP create |
| `subject_id` | required non-empty string | `subject_id` | `subject_id` | Input 1–128 chars; response |
| `claim_key` | required non-empty string | `claim_key` | `claim_key` | Input 1–200 chars; response |
| `source_url` | required HTTP(S) URL by prefix check | `source_url` | `record_json` only | Input 1–2048 chars; response |
| `source_name` | required non-empty string | `source_name` | `record_json` only | Input 1–300 chars; response |
| `collected_at` | required non-empty timestamp string; no parse/format check in model | `collected_at` | `collected_at` | Required input 1–80 chars; response |
| `observation` | required non-empty text | `observation` | `record_json` only | Input 1–10000 chars; response |
| `polarity` | `EvidencePolarity`, defaults to `neutral` | `polarity` | `record_json` only | Enum input, default neutral; response |
| `source_published_at` | optional string; no timestamp parse check in model | `source_published_at` | `record_json` only | Optional max 80 chars; response |
| `source_context` | string, defaults to empty | `source_context` | `record_json` only | Optional max 5000 chars; response |

**Count note:** The table expands Scope into three nested fields. EvidenceItem has 12 top-level dataclass attributes, not 14; the expanded rows are catalogue coordinates.

## 4. ClaimAssessment field inventory

ClaimAssessment has ten top-level dataclass attributes, including Scope.

| Domain attribute | Type / observed invariant | JSON path | PostgreSQL relational column | Authorized HTTP workflow found |
|---|---|---|---|---|
| `assessment_id` | required non-empty string | `assessment_id` | `assessment_id` (PK) | None found |
| `scope.group_id` | required Group scope | `scope.group_id` | `group_id` | None found |
| `scope.company_id` | optional Company scope | `scope.company_id` | **No relational column**; JSON payload only | None found |
| `scope.business_id` | required exact Business scope | `scope.business_id` | `business_id` | None found |
| `subject_type` | required non-empty string | `subject_type` | `subject_type` | None found |
| `subject_id` | required non-empty string | `subject_id` | `subject_id` | None found |
| `claim_key` | required non-empty string | `claim_key` | `claim_key` | None found |
| `classification` | `EvidenceClassification` enum | `classification` | `record_json` only | None found |
| `evidence_ids` | non-empty tuple of unique non-empty strings | `evidence_ids[]` | `record_json` only | None found |
| `rationale` | required non-empty string | `rationale` | `record_json` only | None found |
| `assessed_by` | required non-empty actor string | `assessed_by` | `record_json` only | None found |
| `assessed_at` | required non-empty timestamp string | `assessed_at` | `assessed_at` | None found |

**Count note:** ClaimAssessment has ten top-level attributes; Scope expansion creates two additional nested catalogue coordinates.

## 5. Enum semantics and critical distinctions

### EvidencePolarity

- `supports`
- `contradicts`
- `neutral` (default)

Polarity is a property of an individual observation relative to its claim key. It is not a truth score or source-trust tier.

### EvidenceClassification

- `confirmed`
- `corroborated`
- `unverified`
- `conflicting`
- `outdated`
- `rejected`

Classification is stored on ClaimAssessment, not EvidenceItem. The model does not define the evidence hierarchy, minimum independent-source count, freshness window, reviewer qualification, status transition policy or automatic derivation. The enum labels must not be interpreted as a self-executing verification algorithm.

### Time fields are not interchangeable

- `collected_at`: when TIA says the observation was collected.
- `source_published_at`: optional source publication time.
- `assessed_at`: when the claim assessment was recorded.

The model only requires non-empty strings. It does not parse/validate ISO timestamps or compute freshness. No universal TTL or freshness policy is inferred.

## 6. Codec and storage projection

### JSON codec

- `dump_evidence` serializes all EvidenceItem fields, including complete Group/Company/Business scope, source metadata, observation, polarity, optional publication time and context.
- `load_evidence` reconstructs Scope and EvidencePolarity; `source_context` has a compatibility default of empty string.
- `dump_assessment` serializes all ClaimAssessment fields, including classification, evidence ID list and reviewer attribution.
- `load_assessment` reconstructs Scope, EvidenceClassification and tuple evidence IDs.
- Enum values are stored as strings; tuples are stored as JSON arrays.

### PostgreSQL migrations

Migration `TIA_EVIDENCE_POSTGRES_MIGRATIONS`, version 1, creates two tables:

**`tia_source_evidence` — eight relational columns**
- `evidence_id TEXT PRIMARY KEY`
- `group_id TEXT NOT NULL`
- `business_id TEXT NOT NULL`
- `subject_type TEXT NOT NULL`
- `subject_id TEXT NOT NULL`
- `claim_key TEXT NOT NULL`
- `collected_at TEXT NOT NULL`
- `record_json TEXT NOT NULL`

Index `ix_tia_source_evidence_subject_order` on `(business_id, subject_type, subject_id, collected_at DESC, evidence_id)`.

**`tia_claim_assessments` — eight relational columns**
- `assessment_id TEXT PRIMARY KEY`
- `group_id TEXT NOT NULL`
- `business_id TEXT NOT NULL`
- `subject_type TEXT NOT NULL`
- `subject_id TEXT NOT NULL`
- `claim_key TEXT NOT NULL`
- `assessed_at TEXT NOT NULL`
- `record_json TEXT NOT NULL`

Index `ix_tia_claim_assessments_claim_order` on `(business_id, subject_type, subject_id, claim_key, assessed_at DESC, assessment_id)`.

The migration verification queries assert the eight columns in each table and the two named indexes. No foreign keys are declared in these migration statements. Scope.company_id, source details, polarity, classification, rationale, evidence ID associations and reviewer details remain inside JSON payloads.

### Important scope-projection limitation

Both domain codecs preserve `scope.company_id`, but neither PostgreSQL table has a `company_id` relational column. The adapters' list and assessment evidence-matching queries use Business plus Group/subject/claim coordinates, not Company ID. The authorized counterparty evidence-list facade subsequently filters returned EvidenceItems by exact `item.scope == counterparty.scope`. This does not prove that all other repository consumers enforce exact Company scope. D02 must decide whether this is an intentional JSON-only scope coordinate or a schema/query parity gap; no schema change is proposed here.

### Assessment association behavior

The PostgreSQL and SQLite `add_assessment` implementations first query EvidenceItem IDs matching Group, Business, subject type, subject ID and claim key; they reject assessment references not contained in that set. The association is validated by repository code, not by a declared foreign key. The check and subsequent insert use separate cursor/execute operations under caller-owned transaction management; this inventory does not prove atomicity under every caller or concurrent writer.

The evidence insert uses identifier conflict handling; assessment insert similarly uses assessment ID conflict handling. No content-addressed identity or deduplication by URL/claim/observation is declared by these migrations.

### SQLite reference adapter

The SQLite adapter creates the same two logical tables with seven relational columns for evidence (no relational `collected_at` in this adapter's DDL) and eight for claim assessments. Evidence ordering extracts `collected_at` from `record_json`; assessment ordering uses relational `assessed_at`. It does not declare the PostgreSQL secondary indexes in its initialization code. This is a reference adapter, not proof of deployed SQLite use.

## 7. Repository contract and API/facade trace

### Repository Protocol

`TIAEvidenceRepository` exposes:

- `add_evidence(item)`
- `add_assessment(item)`
- `get_evidence(evidence_id, business_id=...)`
- `list_for_subject(subject_id, business_id=..., subject_type=..., limit=...)`
- `list_assessments(business_id=..., subject_type=..., subject_id=..., claim_key=..., limit=...)`

The Protocol is broader than the current authorized facade/API surface.

### HTTP routes observed in `register_tia_commercial_routes`

| Method | Path | Handler | Facade method |
|---|---|---|---|
| POST | `/api/v1/tia/evidence` | `add_evidence` | `add_evidence_as` |
| GET | `/api/v1/tia/counterparties/{counterparty_id}/evidence` | `list_counterparty_evidence` | `list_counterparty_evidence_as` |

The add-evidence request accepts scope, subject type restricted to `counterparty` or `trade_request`, subject ID, claim key, source URL/name, collected time, observation, polarity, optional source publication time and source context. The handler generates the evidence ID. The response exposes all EvidenceItem fields.

The counterparty evidence list first loads the counterparty, lists records for that Business/subject and filters results by exact scope equality before returning them.

**No ClaimAssessment HTTP route was found in this commercial router. No ClaimAssessment create/list facade method was found in the inspected TIAApplication.** Repository-level support is not an end-user workflow and does not authorize direct use. Any future assessment workflow needs explicit scope authorization, trusted reviewer attribution, audit action, evidence-reference validation, idempotency/transaction semantics and acceptance tests before exposure.

### Facade action observations

| Operation | Permission observed | Audit action / resource |
|---|---|---|
| Add evidence | `tia.evidence.add` | `tia.evidence.add` / `evidence` |
| List counterparty evidence | `tia.counterparty.read` | `tia.evidence.list` / `evidence_collection` |
| Website inspection-generated evidence | `tia.website.inspect` | `tia.evidence.add.website_inspection` / `evidence` per returned record, plus `tia.website.inspect` / `counterparty` |

The facade's add-evidence path checks that subject type is a registered counterparty or trade request and verifies the subject exists in the same Business before adding the evidence. It authorizes against the EvidenceItem's supplied scope. The counterparty list path derives authoritative Business scope and then filters records to the stored counterparty's exact scope.

The Foundation audit helper writes a Business-scoped event with outcome `completed`. This document does not establish append/readback acknowledgement, independent anchor durability, correlation completeness or all failure semantics required by W1.

## 8. Unresolved catalogue decisions and acceptance needs

1. D05 / Data Owner must classify source URLs, source names, observations, source context, claim rationale and reviewer attribution; no classification is assigned here.
2. D02 must decide and test the Company-scope projection/query behavior because `company_id` is in JSON but absent from both PostgreSQL relational schemas and repository matching queries.
3. Policy owners must define source hierarchy, independence/corroboration criteria, claim-specific freshness and what each EvidenceClassification means operationally.
4. Timestamp parsing, timezone/clock provenance and freshness evaluation need explicit contracts; no universal TTL is inferred.
5. A future ClaimAssessment user workflow must be designed as a separately authorized facade/API operation; do not call repository methods directly from an HTTP handler.
6. Reconcile evidence-reference validation under concurrent writes and caller-owned transaction semantics; no foreign-key constraint currently enforces the association.
7. Add executable drift tests comparing dataclass fields, codec keys, relational projections, SQLite/PostgreSQL parity and API projections.
8. Keep EvidenceItem, ClaimAssessment, VerificationCheck, external source records and D03 canonical research evidence as distinct record families.

## 9. Explicit non-claims

- No field classification, retention, transfer, audience, purpose, legal hold or field-level permission is approved.
- No schema, model, API, permission, provider or runtime change is proposed.
- No claim that migrations are deployed or live database schema matches source DDL.
- No claim that evidence polarity or classification proves truth, legal existence, certification or counterparty capability.
- No claim that a ClaimAssessment API/facade workflow currently exists.
- No claim that repository-level association checks alone guarantee atomicity or referential integrity.
- No claim that evidence routes satisfy all W1 authorization/audit acceptance criteria.
- W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 remains OPEN; W2–W7 remain NOT ACCEPTED; production/#455 remains gated.

## 10. Follow-on

After D02 resolves the scope-projection and authorized ClaimAssessment workflow questions, continue with VerificationCheck and website-inspection evidence lineage as separate slices. Do not collapse reviewer assessments, source observations and verification outcomes into one status field.
