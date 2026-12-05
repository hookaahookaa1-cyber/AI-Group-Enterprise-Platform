# D05-W1-EC06-001 — Registry Record Creation & Owner-Authorized Structural Writes

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — revised policy-class boundary only

## 1. Decision

Revise the proposed W1-EC-06 class name from **Registry, Ownership & Entity Changes** to **Registry Record Creation & Owner-Authorized Structural Writes**. Approve the revised class boundary with conditions.

The decision covers bounded Foundation registry creation and the separate Owner-attributed structural-write audit events for these resource types only:

- `group`
- `company`
- `business`
- `legal_entity`
- `department`
- `employee`
- `role`
- `reporting_relationship`

Included action templates:
- `registry.create.{resource_type}`
- `registry.owner_write.{resource_type}`

The observed action values are bounded to the eight resource types above for this disposition.

## 2. Explicit exclusions and deferrals

- `principal_identity` registry creation is assigned to EC-01 Identity, Authentication & Session for policy classification; preserve the source event and do not double-count it as EC-06.
- `assignment` registry creation and Owner-attributed writes are deferred for separate D05 disposition because role assignment may affect effective access and needs explicit reconciliation with EC-02 authorization/permission events and EC-01 workforce identity lifecycle.
- `external_identity.bind` and `external_identity.state` remain EC-01.
- Permission grants, role-permission mappings, authority rules and authorization decisions remain EC-02.
- Approval requests/records and DecisionRecord remain EC-03.
- PolicyRecord, permission catalogue and SoD policy lifecycle remain EC-04.
- This decision does not include registry update, ownership transfer, merge, correction, deletion, deactivation or general read/list actions; no such action family is inferred from the bounded creation producers reviewed.
- The action name `registry.owner_write` means a write performed through an Owner-authorized wrapper. It does not mean that beneficial/legal ownership of the underlying entity changed.
- No legal incorporation or legal-entity status is inferred from a platform registry record. A LegalEntity record remains distinct from Company and Business records and must retain its evidence reference.

## 3. Source and event distinctions

The inspected `RegistryService` appends `registry.create.{resource_type}` with `actor_id="SYSTEM"`, resource identity, scope and outcome `created`. The inspected Owner-only application wrappers append a separate `registry.owner_write.{resource_type}` event with the enrolled Owner employee ID.

For Owner wrapper paths, the registry record, system creation event and Owner-attributed event are intended to commit or roll back together under the repository transaction. These are distinct events with different provenance, not duplicate representations to merge or double-count. Correlation should be preserved where the repository correlation context supplies it.

For direct/internal registry creation paths that do not pass through an Owner wrapper, the observed creation event's actor remains SYSTEM. Do not infer a human actor or claim that the source event alone proves who initiated the higher-level operation.

## 4. Control objective

Preserve attributable, scope-bound evidence that a governed platform registry record was created, distinguishing system-level record creation from the Owner-authorized structural operation that invoked it. Retain stable resource type/ID, actor as actually represented by the source, scope key, action, outcome, occurrence time and correlation where available. Preserve the distinction between platform registry records and legal entities, and between record creation and permission/identity/approval decisions.

## 5. Source-grounded conditions

1. **D02 producer enumeration:** enumerate all reachable call sites for the two dynamic action templates and verify the eight included values. Confirm that `principal_identity` is handled under EC-01 and `assignment` remains deferred pending a separate disposition. The bounded current-module list is not a repository-wide completeness claim.
2. **Actor provenance:** retain `SYSTEM` as the actor on `registry.create.*` events. Retain the enrolled Owner employee ID on `registry.owner_write.*`. Do not replace SYSTEM with the Owner ID or collapse the two records. Determine and document how non-Owner/internal creation call sites are invoked and whether the source attribution is sufficient for their use.
3. **Scope binding:** validate each resource type's scope key and parent relationship: Group, Company, Business, LegalEntity, central organization, Employee, Department and ReportingRelationship. Prove that resource identity and scope cannot be confused or rebound.
4. **Atomicity and failure:** Owner wrapper paths must atomically commit/rollback registry mutation plus both audit events on each supported adapter. Existing test coverage demonstrates rollback for a Group Owner-audit failure; D02 must extend fault injection to every included resource family, including nested Company+Business creation, append rejection, lost acknowledgement and uncertain commit. Preserve UNKNOWN if commit status cannot be established.
5. **No inferred lifecycle coverage:** do not claim updates, transfers, merges, deletion/deactivation or read/list coverage without source-backed producers and a separate D05 decision.
6. **Minimization:** avoid duplicating full entity profiles, employee personal data, legal documents or registration-evidence bytes in audit metadata. Keep stable identifiers and bounded scope references.
7. **Cross-department review:** D02 producer/adapter/fault-test mapping; D01 operational UNKNOWN and incident handling; D04 records/provenance advice; Architecture/Security scope and identity-boundary review; AD-040 independent assurance by an independently appointed reviewer.

## 6. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_foundation/registry_service.py`: ten dynamic resource types currently passed to `_record_registry_creation`; each observed registration appends a Foundation AuditEvent with SYSTEM actor and runs in a repository transaction.
- `src/group_foundation/application.py`: Owner-only wrappers use `_require_owner_context`, `_create_registry_record_as_owner` and `_audit_owner_registry_write`; the inspected callers include Group, Company, Business, LegalEntity, Department, Employee, Role, Assignment, PrincipalIdentity and ReportingRelationship. `create_company_and_business_as_owner` writes Company and Business within one outer transaction and appends separate Owner-attributed events.
- `src/group_foundation/models.py`: Group, Company, Business, LegalEntity, Department, Employee, JobRole, Assignment, PrincipalIdentity and ReportingRelationship are distinct record types.
- `docs/implementation/W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md` §3 and bounded dynamic-template enumeration.
- `tests/test_registry_owner_write_atomicity.py`: demonstrates that failure to append `registry.owner_write.group` rolls back the Group record and its `registry.create.group` event.
- `tests/test_registry_application.py`: exercises registry/business scoping and access behavior but is not a complete audit producer/failure matrix.

This is a bounded source review, not a complete repository census, legal opinion, technical acceptance or independent assurance. Existing transaction tests do not prove production durability or every resource-type failure path.

## 7. Not approved

No assignment lifecycle disposition, permission grant, identity appointment, role/authority delegation, individual entity creation, legal incorporation, ownership transfer, schema/API/event envelope, witness requirement or bridge, provider/topology, credentials/key custody, retention, legal hold, deletion, replay/restore, deployment, production activation or phase acceptance is approved. EC-07 through EC-11 remain pending D05 disposition. W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.
