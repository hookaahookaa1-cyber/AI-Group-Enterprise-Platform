# D05-W1-FND074-001 — Company Factory Provisioning Row Disposition

**Decision date:** 2026-12-09  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — exact row-level policy disposition only  
**Policy class:** W1-EC-07 — Workflow, Task & Operational Output  
**Exact Foundation action:** `company_factory.provision`  
**Related:** FND-074; D05-W1-EC07-001; D02-W1-FND074; Issue #521.

## 1. Decision

Classify the exact Company Factory provisioning event emitted by CompanyProvisioningApplicationService.provision as **WITNESS_REQUIRED** for future implementation.

The event records a high-impact structural provisioning operation after exact Owner approval. It creates Company and Business registry records plus a CompanyProvisioningRecord under one Foundation SQLite transaction. The event itself records only the provisioning outcome `registered_planned`.

## 2. Exact row mapping

| Field | Source value |
|---|---|
| D05 class | EC-07 |
| action | `company_factory.provision` |
| resource_type | `company_provisioning` |
| resource_id | provisioning record ID |
| actor_id | authenticated Owner employee ID returned by `_require_owner_context` |
| scope_key | exact approval scope derived from the blueprint |
| outcome | `registered_planned` |
| event_id | deterministic from provisioning record ID |
| correlation_id | caller-supplied provisioning correlation ID |
| reason | bounded source references to blueprint ID/version and approval request ID; D04 minimization remains open |

## 3. Rationale and boundaries

- D05-W1-EC07-001 already includes Company Factory provisioning in EC-07 and requires attributable workflow/operational-output evidence.
- The event is distinct from the EC-03 Owner approval decision and the EC-06 Company/Business registry creation events. It records the aggregate provisioning result and must not be silently collapsed into either.
- The operation is authorized through an exact Owner approval request and authenticated Owner employee context; scope is taken from the approval scope for the selected blueprint.
- `registered_planned` is a registry/planning status only. This event does not prove legal formation, workforce assignment, permission grant, system deployment, spending, customer activity or operational launch.
- WITNESS_REQUIRED is a future evidence-policy classification, not proof that an independent witness is currently wired or durable.

## 4. Conditions and remaining controls

1. The SQLite reference regression `test_successful_commit_with_lost_ack_retries_by_blueprint_version` now executes COMMIT successfully and then loses the acknowledgement; a fresh file-backed connection retry resolves the same provisioning record and one exact event using the stable `(blueprint_id, blueprint_version)` key. D02 must still establish production adapter conformance and process-restart recovery.
2. D02 must define typed append/commit acknowledgement, exact-event read-back, conflict handling and process-restart recovery. The current repository append returns no typed receipt.
3. D04 must approve the reason-field allowlist and size bounds; no arbitrary rationale or sensitive payload should be retained.
4. Independent audit durability, production database/adapter conformance, production composition and AD-040 independent assurance remain mandatory.
5. Retry after a newer blueprint version supersedes the provisioned version remains uncharacterized.

## 5. Non-authorization

This decision does not authorize a live witness mapping, schema/API/runtime change, provider, credential, permission, legal formation, workforce assignment, deployment, spending, launch or production operation. It closes only the D05 row-level classification for this exact event. FND-074 D02 technical closure, W1 and Issue #521 remain OPEN.
