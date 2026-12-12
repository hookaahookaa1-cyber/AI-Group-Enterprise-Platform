# W1 Producer-to-Sink Conformance Inventory — working baseline

**Date:** 12 December 2026  
**Repository baseline at initial inventory pass:** `main` at `cb6671bceb145776c0d245eae36ccc039eb749b2` (superseded by current-main revalidation below; do not treat as current)  
**Source schedule:** `docs/implementation/W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md` (77 bounded direct `AuditEvent` constructor rows)  
**Status:** WORKING INVENTORY / INCOMPLETE — NOT AN ACCEPTANCE, CERTIFICATION OR PRODUCER-MIGRATION AUTHORIZATION

## 1. Purpose and use

This document turns the existing D05 row-level policy schedule into a traceable producer-to-sink conformance worklist. It deliberately preserves the exact D05 source rows and records missing conformance evidence as UNKNOWN rather than inferring it from an event class, action name, scope string, merged test, or a different producer.

This is not yet the authoritative completed inventory: the source/call-site census is bounded, actor/scope/transaction/sink/read-back/recovery evidence has not been mapped for every row, and the 11 injected/alternate audit ports remain a separate inventory population. No producer is declared conformant by this document.

## 2. Governing constraints

1. Keep Foundation `AuditEvent`, Group Tool witness, `SecretAccessAuditEvent`, Task Output audit, TIA source outboxes and relay copies as distinct source/sink paths. Never count a relay copy as a new business event or treat one sink's acknowledgement as another sink's receipt.
2. Preserve D05's exact action/resource/outcome finite sets. Unlisted dynamic values remain UNKNOWN; no wildcard expansion.
3. Treat actor identity and actor kind as separate facts. Do not equate employee, principal, worker, role, service or credential identifiers without an approved trusted mapping.
4. Treat `scope_key` / `scope_ref` as opaque source values. No delimiter parsing, prefix matching, mutable-current-state ancestry inference or scope widening.
5. Separate operation outcome, source append outcome, Foundation relay outcome, witness receipt, recovery/history completeness, incident creation and notification delivery.
6. UNKNOWN, FOUND_CONFLICT, incomplete history or contradictory evidence is a hold/quarantine condition; no blind retry, replacement identity or replay.
7. SQLite and in-memory adapters are reference/test evidence only. They do not prove production durability, independent witness custody, production adapter conformance or W0/W1 acceptance.
8. No runtime/API/schema/permission/provider/credential/key/retention/export/deployment change or producer migration is authorized by this inventory.

## 3. Inventory populations — do not combine counts

| Population | Current bounded evidence | Inventory treatment |
|---|---|---|
| Direct Foundation AuditEvent constructors | 77 rows in the D05 schedule | Enumerated below as FND-001–FND-077; per-row technical proof remains incomplete |
| TIAApplication helper calls | Current-main source `src/tia/application.py` blob `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5`: 26 `_audit` call expressions; 22 exact action values covered by D05 FND-062; 2 additional dynamic action alternatives remain UNKNOWN | Caller fan-in to FND-062; not additional constructors; unlisted/dynamic values remain UNKNOWN |
| Injected/alternate audit ports | 11 ports/interfaces identified in the cross-domain status note | Separate population; not interchangeable with Foundation AuditEvent and not expanded into invented constructor rows here |
| Wrapper/helper caller fan-in | Authorization wrappers, API routes, TIA agent and other callers | Must be linked to the owning producer row; not counted as a new sink or event constructor |

## 4. Per-row source inventory and conformance gaps

For each row, the D05 schedule is authoritative only for the exact source expression and bounded policy disposition shown. The additional dimensions are intentionally marked UNKNOWN until supported by source code, reachable caller tests, contract evidence and exact-head CI.

### FND-001

**D05 source row (verbatim):**

```text
| FND-001 | src/group_foundation/access_control.py:139 | EC-02 | "access.grant" | "permission_grant" | self.scope_key(grant.business_id) | "approved" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-002

**D05 source row (verbatim):**

```text
| FND-002 | src/group_foundation/access_control.py:152 | EC-02 | "access.revoke" | "permission_grant" | self.scope_key(grant.business_id) | "completed" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-003

**D05 source row (verbatim):**

```text
| FND-003 | src/group_foundation/access_control.py:161 | EC-02 | permission | "business" | f"business:{business_id}" | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-004

**D05 source row (verbatim):**

```text
| FND-004 | src/group_foundation/access_control.py:170 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-005

**D05 source row (verbatim):**

```text
| FND-005 | src/group_foundation/access_control.py:179 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-006

**D05 source row (verbatim):**

```text
| FND-006 | src/group_foundation/access_control.py:187 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-007

**D05 source row (verbatim):**

```text
| FND-007 | src/group_foundation/access_control.py:196 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-008

**D05 source row (verbatim):**

```text
| FND-008 | src/group_foundation/access_control.py:210 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-009

**D05 source row (verbatim):**

```text
| FND-009 | src/group_foundation/access_control.py:226 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-010

**D05 source row (verbatim):**

```text
| FND-010 | src/group_foundation/access_control.py:241 | EC-02 | permission | "business" | self.scope_key(business_id) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-011

**D05 source row (verbatim):**

```text
| FND-011 | src/group_foundation/access_control.py:249 | EC-02 | permission | "business" | self.scope_key(business_id) | "allowed" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-012

**D05 source row (verbatim):**

```text
| FND-012 | src/group_foundation/permission_governance.py:57 | EC-02 | "authority_rule.create" | "approval_authority_rule" | scope_key | "draft" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-013

**D05 source row (verbatim):**

```text
| FND-013 | src/group_foundation/permission_governance.py:87 | EC-02 | "authority_rule.transition" | "approval_authority_rule" | current.scope_key | target.value | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-014

**D05 source row (verbatim):**

```text
| FND-014 | src/group_foundation/permission_governance.py:109 | EC-04 | "permission_catalog.create" | "permission_definition" | "governance:permission_catalog" | "draft" | WITNESS_REQUIRED | Permission-catalogue/control configuration change; exact scope/version and independent witness evidence gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-015

**D05 source row (verbatim):**

```text
| FND-015 | src/group_foundation/permission_governance.py:142 | EC-04 | "permission_catalog.transition" | "permission_definition" | "governance:permission_catalog" | target.value | WITNESS_REQUIRED | Permission-catalogue/control configuration change; exact scope/version and independent witness evidence gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-016

**D05 source row (verbatim):**

```text
| FND-016 | src/group_foundation/permission_governance.py:187 | EC-02 | "role_permission.grant" | "role_permission" | (f"business:{mapping.scope.business_id}" if mapping.scope.business_id | "approved" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-017

**D05 source row (verbatim):**

```text
| FND-017 | src/group_foundation/permission_governance.py:203 | EC-02 | "role_permission.revoke" | "role_permission" | f"group:{mapping.scope.group_id}" | "revoked" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-018

**D05 source row (verbatim):**

```text
| FND-018 | src/group_foundation/approval_workflow.py:82 | EC-03 | "provider_usage_overrun_artifact.create" | "provider_usage_overrun_approval" | request.scope_key | "pending" | FOUNDATION_ONLY | Pending artifact creation is preparatory, not approval or spend authorization. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-019

**D05 source row (verbatim):**

```text
| FND-019 | src/group_foundation/approval_workflow.py:148 | EC-03 | "approval_request.create" | "approval_request" | scope_key | "draft" | FOUNDATION_ONLY | Draft/evidence attachment/withdrawal; retain native Foundation history without adding witness friction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-020

**D05 source row (verbatim):**

```text
| FND-020 | src/group_foundation/approval_workflow.py:228 | EC-03 | "approval_request.evidence.attach" | "approval_request" | request.scope_key | "attached" | FOUNDATION_ONLY | Draft/evidence attachment/withdrawal; retain native Foundation history without adding witness friction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-021

**D05 source row (verbatim):**

```text
| FND-021 | src/group_foundation/approval_workflow.py:253 | EC-03 | "approval_request.submit" | "approval_request" | request.scope_key | "submitted" | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-022

**D05 source row (verbatim):**

```text
| FND-022 | src/group_foundation/approval_workflow.py:291 | EC-03 | "approval_request.review" | "approval_request" | request.scope_key | target.value | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-023

**D05 source row (verbatim):**

```text
| FND-023 | src/group_foundation/approval_workflow.py:336 | EC-03 | "provider_usage_overrun_artifact.approve" | "provider_usage_overrun_approval" | request.scope_key | "approved" | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-024

**D05 source row (verbatim):**

```text
| FND-024 | src/group_foundation/approval_workflow.py:343 | EC-03 | "approval_request.final_decision" | "approval_request" | request.scope_key | target.value | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-025

**D05 source row (verbatim):**

```text
| FND-025 | src/group_foundation/approval_workflow.py:365 | EC-03 | "approval_request.withdraw" | "approval_request" | request.scope_key | "withdrawn" | FOUNDATION_ONLY | Draft/evidence attachment/withdrawal; retain native Foundation history without adding witness friction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-026

**D05 source row (verbatim):**

```text
| FND-026 | src/group_foundation/approval_workflow.py:396 | EC-03 | "provider_usage_overrun_artifact.revoke" | "provider_usage_overrun_approval" | request.scope_key | "revoked" | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-027

**D05 source row (verbatim):**

```text
| FND-027 | src/group_foundation/approval_workflow.py:453 | EC-03 | "approval.record" | "approval" | approval.scope_key | "approved" | WITNESS_REQUIRED | Governed review/final decision or exceptional usage approval/revocation; this does not authorize the underlying external action. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-028

**D05 source row (verbatim):**

```text
| FND-028 | src/group_foundation/scoped_access.py:145 | EC-02 | permission | resource_type | self.scope_key_for(scope) | "denied" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-029

**D05 source row (verbatim):**

```text
| FND-029 | src/group_foundation/scoped_access.py:198 | EC-02 | permission | resource_type | self.scope_key_for(scope) | "allowed" | UNKNOWN / NOT_PROVABLE | Caller/catalogue-supplied permission value; finite active catalogue and all reachable callers are unproven. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-030

**D05 source row (verbatim):**

```text
| FND-030 | src/group_foundation/scoped_access.py:225 | EC-02 | "permission.grant" | resource_type | self.scope_key_for(scope) | "allowed" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-031

**D05 source row (verbatim):**

```text
| FND-031 | src/group_foundation/scoped_access.py:243 | EC-02 | "permission.revoke" | resource_type | self.scope_key_for(grant.scope) | "allowed" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-032

**D05 source row (verbatim):**

```text
| FND-032 | src/group_foundation/request_boundary.py:86 | EC-01 | "identity.authentication.failure" | "authentication_attempt" | "identity" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-033

**D05 source row (verbatim):**

```text
| FND-033 | src/group_foundation/request_boundary.py:99 | EC-01 | "request.authentication_boundary.denied" | "authenticated_request" | "identity" | "denied" | WITNESS_REQUIRED | D05-W1-EC01-002 classifies this exact trusted request-context/session revalidation denial under EC-01; D02 append/identity semantics, D04 field minimization, exact opaque-scope resolution, Architecture/Security and AD-040 remain gating conditions. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-034

**D05 source row (verbatim):**

```text
| FND-034 | src/group_foundation/workforce_identity.py:58 | EC-02 | "access.revoke.identity_lifecycle" | "permission_grant" | f"business:{grant.business_id}" | "completed" | WITNESS_REQUIRED | Access/permission/authority change; exact source actor/scope/transaction and metadata-linkage contract still gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-035

**D05 source row (verbatim):**

```text
| FND-035 | src/group_foundation/workforce_identity.py:65 | EC-01 | "identity.lifecycle.transition" | "principal_identity" | f"employee:{identity.employee_id}" | target.value | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-036

**D05 source row (verbatim):**

```text
| FND-036 | src/group_foundation/application.py:125 | EC-01 | "identity.authentication.failure" | "authentication_attempt" | "identity" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-037

**D05 source row (verbatim):**

```text
| FND-037 | src/group_foundation/application.py:142 | EC-01 | "identity.authentication.denied" | "principal_identity" | f"employee:{principal.employee_id}" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-038

**D05 source row (verbatim):**

```text
| FND-038 | src/group_foundation/application.py:166 | EC-01 | "identity.authentication.success" | "identity_session" | f"employee:{principal.employee_id}" | "authenticated" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-039

**D05 source row (verbatim):**

```text
| FND-039 | src/group_foundation/application.py:186 | EC-01 | "identity.workload.authentication.failure" | "workload_credential" | "identity:workload" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-040

**D05 source row (verbatim):**

```text
| FND-040 | src/group_foundation/application.py:207 | EC-01 | "identity.workload.authentication.denied" | "workload_identity" | f"employee:{principal.employee_id}" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-041

**D05 source row (verbatim):**

```text
| FND-041 | src/group_foundation/application.py:231 | EC-01 | "identity.workload.assignment.denied" | "workload_identity" | f"business:{scope.business_id}" | "denied" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-042

**D05 source row (verbatim):**

```text
| FND-042 | src/group_foundation/application.py:250 | EC-01 | "identity.workload.authentication.success" | "workload_identity" | f"employee:{principal.employee_id}" | "authenticated" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-043

**D05 source row (verbatim):**

```text
| FND-043 | src/group_foundation/application.py:349 | EC-01 | "identity_session.revoke_boundary_validation_failure" | "identity_session" | f"employee:{context.principal.employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-044

**D05 source row (verbatim):**

```text
| FND-044 | src/group_foundation/application.py:410 | EC-01 | "identity_session.revoke_self" | "identity_session" | f"employee:{employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-045

**D05 source row (verbatim):**

```text
| FND-045 | src/group_foundation/application.py:430 | EC-01 | "identity_session.revoke_admin" | "identity_session" | f"employee:{session.employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-046

**D05 source row (verbatim):**

```text
| FND-046 | src/group_foundation/application.py:449 | EC-01 | "identity_session.inventory" | "employee" | f"employee:{employee_id}" | "read" | FOUNDATION_ONLY | Read-only inventory; preserve native access history without witness gating. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-047

**D05 source row (verbatim):**

```text
| FND-047 | src/group_foundation/application.py:482 | EC-01 | "identity_session.revoke_employee" | "identity_session" | f"employee:{employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-048

**D05 source row (verbatim):**

```text
| FND-048 | src/group_foundation/application.py:509 | EC-01 | "external_identity.bind" | "external_identity_binding" | f"employee:{binding.employee_id}" | "active" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-049

**D05 source row (verbatim):**

```text
| FND-049 | src/group_foundation/application.py:549 | EC-01 | "identity_session.revoke_external_identity" | "identity_session" | f"employee:{binding.employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-050

**D05 source row (verbatim):**

```text
| FND-050 | src/group_foundation/application.py:557 | EC-01 | "external_identity.state" | "external_identity_binding" | f"employee:{binding.employee_id}" | "active" if active else "inactive" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-051

**D05 source row (verbatim):**

```text
| FND-051 | src/group_foundation/application.py:586 | EC-05 | f"evidence.{action}" | "evidence" | scope_key | outcome | EXCLUDED_WITH_REASON | Evidence resource lifecycle uses a resource-reference scope; excluded from this organizational-scope witness schedule, not from native evidence controls. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-052

**D05 source row (verbatim):**

```text
| FND-052 | src/group_foundation/application.py:946 | EC-05 | "audit_history.read" | "audit_history" | "governance:audit" | "allowed" if is_owner else "denied" | EXCLUDED_WITH_REASON | Owner-only read observation; no export/download permission or witness requirement inferred. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-053

**D05 source row (verbatim):**

```text
| FND-053 | src/group_foundation/application.py:1001 | EC-01 | "identity_session.revoke_lifecycle" | "identity_session" | f"employee:{identity.employee_id}" | "revoked" | WITNESS_REQUIRED | Authentication, identity binding/lifecycle or session revocation is a trust-boundary event; identity scope is not organizational scope and exact mapping gates implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-054

**D05 source row (verbatim):**

```text
| FND-054 | src/group_foundation/application.py:1020 | EC-06 (principal_identity→EC-01; assignment deferred) | f"registry.owner_write.{resource_type}" | resource_type | scope_key | "created" | MIXED — WITNESS_REQUIRED for Group/Company/Business/LegalEntity/Department/Employee/Role/ReportingRelationship; UNKNOWN for assignment and EC-01 principal_identity | Only eight structural resources are approved in EC-06. Exact dynamic value set and opaque scope binding remain gates. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-055

**D05 source row (verbatim):**

```text
| FND-055 | src/group_foundation/governance.py:240 | EC-03 / EC-04 | {decision.create, decision.transition, policy.create, policy.transition} | {decision, policy} | scope_key validated on create; persisted record scope on transition | created / target.value | MIXED — FOUNDATION_ONLY for decision.create and policy.create; decision.transition WITNESS_REQUIRED for submitted/under_review/approved/rejected/deferred/superseded and FOUNDATION_ONLY for withdrawn; policy.transition WITNESS_REQUIRED for active/inactive/retired | Exact four callers and finite outcome sets are source-verified under D05-W1-FND055-001; D02 actor/principal, authorization, append/ack, stable identity, correlation and D04 rationale conditions remain open. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-056

**D05 source row (verbatim):**

```text
| FND-056 | src/group_foundation/evidence.py:230 | EC-05 | "evidence.register" | "evidence" | scope_key | "stored_unverified" | EXCLUDED_WITH_REASON | Evidence resource lifecycle uses a resource-reference scope; excluded from this organizational-scope witness schedule, not from native evidence controls. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-057

**D05 source row (verbatim):**

```text
| FND-057 | src/group_foundation/evidence.py:323 | EC-05 | "evidence.integrity_check" | "evidence" | scope_key | updated.status.value | EXCLUDED_WITH_REASON | Evidence resource lifecycle uses a resource-reference scope; excluded from this organizational-scope witness schedule, not from native evidence controls. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-058

**D05 source row (verbatim):**

```text
| FND-058 | src/group_foundation/sod_policy_registry.py:141 | EC-04 | "foundation.sod_policy.create_draft" | "foundation_sod_policy" | f"group:{policy.group_id}" | "draft" | FOUNDATION_ONLY | Draft creation is preparatory; preserve Foundation source record. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-059

**D05 source row (verbatim):**

```text
| FND-059 | src/group_foundation/sod_policy_registry.py:210 | EC-04 | "foundation.sod_policy.approve" | "foundation_sod_policy" | f"group:{current.policy.group_id}" | "approved" | WITNESS_REQUIRED | Approved SoD policy changes control enforcement; exact group scope and Owner attribution gate implementation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-060

**D05 source row (verbatim):**

```text
| FND-060 | src/group_foundation/registry_service.py:18 | EC-06 (principal_identity→EC-01; assignment deferred) | f"registry.create.{resource_type}" | resource_type | scope_key | "created" | MIXED — FOUNDATION_ONLY for eight approved resources; UNKNOWN for assignment and EC-01 principal_identity | System-level creation remains Foundation-only in this schedule; no wildcard resource type. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-061

**D05 source row (verbatim):**

```text
| FND-061 | src/tia/agents/audit_sink.py:71 | EC-08 | "tia.tool.invoke" | "tia_tool_invocation" | scope_key | outcome | MIXED — FOUNDATION_ONLY for policy-bound READ_ONLY; WITNESS_REQUIRED for policy-bound INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT; UNKNOWN / NOT_PROVABLE for role-only actor form across all effect classes | D05-W1-FND061-001; policy-bound worker actor is employee-bound in the integrated reference test, while role-only role_id is not accepted for attributable-actor closure; D02 must bind actor kind/effect class and preserve role/worker distinction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-062

**D05 source row (verbatim):**

```text
| FND-062 | src/tia/application.py:89 | EC-08 | action | resource_type | f"business:{business_id}" | "completed" | MIXED — FOUNDATION_ONLY for the 22 exact TIAApplication._audit actions enumerated in D05-W1-EC08-001 and D05-W1-FND062-001; UNKNOWN for any unlisted helper values | Current-main source adds `tia.operational_analysis.run` / `tia.operational_analysis.reuse` at line 601; neither appears in the 22-action D05 list and both remain UNKNOWN / NOT_PROVABLE pending exact disposition. `tia.rfq.submit` is the authorization permission key; `tia.rfq.dispatch` is EC-03 ApprovalRequest action, not a TIAApplication audit event. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-063

**D05 source row (verbatim):**

```text
| FND-063 | src/tia/agents/reconciliation_outbox.py:53 | EC-09 | f"tia.provider_reconciliation.{entry['action'].lower()}" | ReconciliationOutboxRelay.RESOURCE_TYPE | scope_key | entry["outcome"] | MIXED — WITNESS_REQUIRED for settle_confirmed_result/owner_approved_usage_overrun; FOUNDATION_ONLY for release_confirmed_not_executed; UNKNOWN otherwise | Finite reconciliation lifecycle; policy eligibility only, no paid provider use or spend authorization. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-064

**D05 source row (verbatim):**

```text
| FND-064 | src/tia/agents/reconciliation_outbox.py:142 | EC-09 | action | "tia_provider_usage" | f"business:{entry['business_id']}" | entry["outcome"] | MIXED — WITNESS_REQUIRED for settled; FOUNDATION_ONLY for reservation_recorded/released_before_invocation; UNKNOWN otherwise | Finite provider usage lifecycle; no paid provider or spending authorization. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-065

**D05 source row (verbatim):**

```text
| FND-065 | src/tia/agents/model_usage_audit.py:220 | EC-09 | f"tia.model_usage.{item.event_type}" | "tia_model_usage" | self._scope_key(item) | item.lifecycle_status | MIXED — WITNESS_REQUIRED for invocation_counted/invocation_outcome_uncertain; FOUNDATION_ONLY for reservation_created/released_before_invocation; UNKNOWN otherwise | Actual/uncertain invocation accounting is material; no provider spend is authorized. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-066

**D05 source row (verbatim):**

```text
| FND-066 | src/group_operating_systems/catalog/approval_application.py:422 | EC-03 | "catalog.approval.case.created" | "catalog_approval_case" | self._scope_key(scope) | "created" | FOUNDATION_ONLY | Case creation is preparatory, not final decision or activation. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-067

**D05 source row (verbatim):**

```text
| FND-067 | src/group_operating_systems/catalog/approval_application.py:476 | EC-03 | "catalog.approval.case.read" | "catalog_approval_case" | self._scope_key(case.scope) | "read" | EXCLUDED_WITH_REASON | Read-only case/event access; no witness friction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-068

**D05 source row (verbatim):**

```text
| FND-068 | src/group_operating_systems/catalog/approval_application.py:488 | EC-03 | "catalog.approval.events.read" | "catalog_approval_case" | self._scope_key(case.scope) | "read" | EXCLUDED_WITH_REASON | Read-only case/event access; no witness friction. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-069

**D05 source row (verbatim):**

```text
| FND-069 | src/group_operating_systems/catalog/approval_application.py:540 | EC-03 | f"catalog.approval.{event}" | "catalog_approval_case" | self._scope_key(case.scope) | updated.status.value | MIXED — WITNESS_REQUIRED for submitted/reviewed/ceo_decision/director_decision; FOUNDATION_ONLY for withdrawn; UNKNOWN otherwise | Exact catalog state-event values only; read events remain excluded. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-070

**D05 source row (verbatim):**

```text
| FND-070 | src/group_operating_systems/strategy/venture_task_binding_application.py:342 | EC-07 | "venture.task_binding.proposed" | "venture_task_binding" | self._scope_key(plan.scope) | "proposed" | FOUNDATION_ONLY | Internal planning/task-binding proposal or review; no external/financial commitment evidenced. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-071

**D05 source row (verbatim):**

```text
| FND-071 | src/group_operating_systems/strategy/venture_task_binding_application.py:397 | EC-07 | "venture.task_binding.reviewed" | "venture_task_binding" | self._scope_key(proposal.scope) | review.outcome.value | FOUNDATION_ONLY | Internal planning/task-binding proposal or review; no external/financial commitment evidenced. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-072

**D05 source row (verbatim):**

```text
| FND-072 | src/group_operating_systems/strategy/venture_task_binding_application.py:415 | EC-07 | "venture.task_binding.read" | "venture_task_binding" | self._scope_key(proposal.scope) | "read" | EXCLUDED_WITH_REASON | Read/list observation; no witness gate. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-073

**D05 source row (verbatim):**

```text
| FND-073 | src/group_operating_systems/strategy/venture_task_binding_application.py:432 | EC-07 | "venture.task_binding.list" | "venture_evaluation_plan" | self._scope_key(plan.scope) | "read" | EXCLUDED_WITH_REASON | Read/list observation; no witness gate. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-074

**D05 source row (verbatim):**

```text
| FND-074 | src/group_operating_systems/strategy/company_provisioning.py:389 | EC-07 | "company_factory.provision" | "company_provisioning" | scope_key | record.status.value | WITNESS_REQUIRED | D05-W1-FND074-001: exact Owner-approved Company Factory provisioning creates Company/Business plus provisioning record and emits registered_planned; no legal formation or launch inference. SQLite reference successful-COMMIT/lost-ack retry is covered; D02 typed acknowledgement/read-back, D04 reason minimization, independent assurance and production conformance remain open. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-075

**D05 source row (verbatim):**

```text
| FND-075 | src/group_operating_systems/workforce/company_factory_fit_service.py:189 | EC-07 | "company_factory.workforce_fit.assess" | "company_workforce_fit_assessment" | f"business:{preparation.business_id}" | result.status.value | FOUNDATION_ONLY | Assessment output, not provisioning or legal commitment. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-076

**D05 source row (verbatim):**

```text
| FND-076 | src/group_operating_systems/strategy/company_factory_owner_decision.py:272 | EC-03 | "company_factory.owner_decision.create" | "company_factory_owner_decision" | f"business:{scope.business_id}" | "draft" | FOUNDATION_ONLY | Draft Owner-decision preparation artifact, not final decision or commitment. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |

### FND-077

**D05 source row (verbatim):**

```text
| FND-077 | src/group_operating_systems/strategy/company_factory_workforce_preparation.py:469 | EC-07 | "company_factory.workforce_preparation.create" | "company_workforce_preparation" | f"business:{decision.business_id}" | "draft" | FOUNDATION_ONLY | Workforce-preparation artifact, not a final staffing commitment. |
```

| Conformance dimension | Current evidence status |
|---|---|
| Producer/action/resource/policy disposition | See verbatim D05 row above; bounded policy classification only |
| Stable source event / transition identity | UNKNOWN — not established by this row schedule |
| Actor kind and authenticated identity namespace | UNKNOWN — requires source/context/caller proof |
| Exact scope provenance and historical ancestry | UNKNOWN — row expression is not a trusted scope-resolution proof |
| Transaction owner and atomicity boundary | UNKNOWN — requires call-path and same-connection/UoW evidence |
| Sink identity and source-vs-relay separation | UNKNOWN — must be traced to concrete repository/port and kept distinct from witness/outbox copies |
| Typed append acknowledgement | UNKNOWN — no row-level acknowledgement evidence recorded here |
| Exact-event read-back / completeness proof | UNKNOWN — no row-level read-back evidence recorded here |
| Retry, restart, quarantine and recovery behavior | UNKNOWN — requires D01/D02 source-specific evidence |
| Named tests and exact-head CI | NOT MAPPED — must be linked before row can be marked conformant |


## 5. Separate 11-port inventory — source-specific and not Foundation constructors

The policy/behavior review is `W1_D02_11_AUDIT_PORTS_CURRENT_MAIN_REVALIDATION_2026-12-10.md` (its stated baseline was `c1f600b7395b7627f51aa24aff2141ef8be03b29`). The 11 source files were independently re-fetched from current main `298d551de3e6c2eb998dfac44131bd2e618e6170` for this inventory; the blob SHAs and exact audit call lines below are current-tip checks. The earlier 10-Dec review remains the source for bounded policy and transaction observations, not a substitute for fresh Architecture/Security acceptance.

| Port | Current-main source blob SHA | Exact audit call lines | D05 disposition | Key sink/transaction/identity gap |
|---|---|---|---|---|
| WorkloadExchangeAuditSink | `0a5120bf9f726c5257b26eb48a3d0546d1c41aab` — `src/group_foundation/cloud_run_workload_identity.py` | 94,98 | DEFERRED — candidate EC-01 only | No event ID, correlation, exact org scope, stream/version or typed ack; issue may succeed before audit failure; no concrete sink/composition established |
| TaskCreationAuditSink | `2d652033d4912df49e74ef11fde19a5a1aaccc5f` — `src/group_operating_systems/tasks/application.py` | 140 | NOT INCLUDED in EC-07 | Shared transaction covers task/contracts, not proven to include injected sink; concrete sink/stream not identified |
| TaskTransitionAuditSink | `9dc9acd6febd6756287374d23ed0a5564cf0b6d2` — `src/group_operating_systems/tasks/lifecycle_application.py` | 275 | NOT INCLUDED in EC-07 | Transaction covers task/contract/capacity operations; sink connection is not verified |
| TaskOutputAuditSink | `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7` — `src/group_operating_systems/tasks/outputs.py` | 459,488,523,595 | INCLUDED only for five exact EC-07 actions: `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` | Port remains injected; no concrete durable sink/composition or typed acknowledgement established |
| HandoffAuditSink | `b1860c57960071768e44302a75c53e3751382bb0` — `src/group_operating_systems/tasks/handoffs.py` | 636,747 | NOT INCLUDED in EC-07 | Shared handoff/task transaction does not prove sink connection; no concrete sink/stream identified |
| OperationsReadAuditSink | `649ada575315dbc04788b035af626cb7d03544d3` — `src/group_operating_systems/operations/query_service.py` | 131 | NOT INCLUDED in EC-07 | Called after query result assembly; no typed receipt or concrete sink backing established |
| EvaluationRunAuditSink | `25151f43578f9f6078c297d8c17547d5caec88f0` — `src/group_operating_systems/evaluation/runner.py` | 369,380,458 | NOT INCLUDED in EC-07 | Start/completion around execution; run repository and audit sink are independent injected dependencies; no exact scope field observed |
| TalentProfileAuditSink | `826d8015e238a22014f975dfd3c834bb3babfc3` — `src/group_operating_systems/hr/service.py` | 117,148,173,199 | UNCLASSIFIED | Employee/talent data purpose/minimization and D05 class unresolved; sink connection not verified |
| AgentCapabilityProfileAuditSink | `9855622383a8646723cc5b56a3fe67db87760f4c` — `src/group_operating_systems/workforce/agent_service.py` | 108,137,162 | UNCLASSIFIED | Agent workforce profile is distinct from human talent profile; D05/D04 class and purpose unresolved |
| TalentMatchAuditSink | `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4` — `src/group_operating_systems/hr/matching.py` | 281,301,313 | UNCLASSIFIED | Capacity reservation ordering, source transaction and sink are not established |
| AgentCapabilityMatchAuditSink | `e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d` — `src/group_operating_systems/workforce/agent_matching.py` | 217,237,250 | UNCLASSIFIED | Concurrency reservation ordering, source transaction and sink are not established |

The 10-Dec review reports that bounded constructor searches found test compositions only for the reviewed service constructors; this does not prove absence of alternate factories, reflection, external launch configuration or hosted wiring. It also confirms that no one of these ports is approved for a Foundation-to-Group-Tool witness bridge.

### 5.1 Per-port closure rule

Each of the eleven ports requires its own exact record of source event/action/outcome, actor namespace, scope shape, call order, source transaction, sink composition, acknowledgement, read-back/recovery and tests. A shared interface name or shared transaction context does not establish sink participation. The four workforce/talent ports remain unclassified; do not assign them to EC-06/EC-07 by inference. The five Task Output actions remain the only exact D05 inclusion in this eleven-port population, and even those are not implementation-conformant until a concrete durable sink and its acknowledgement are proven.

## 6. Acceptance evidence required to close an inventory row

A row may be changed from UNKNOWN only when its evidence bundle identifies:

- exact source file, symbol, call site and reachable caller boundary;
- immutable source identity and event-class/action/resource/outcome semantics;
- authenticated actor kind and identity namespace, including spoofing/role-only negative cases;
- exact scope value and authoritative versioned mapping where canonical ancestry is required;
- actual transaction owner, connection identity and commit/rollback boundary;
- concrete sink and typed acknowledgement, without conflating source, relay and witness;
- exact same-identity read-back with same-content, conflicting-content, complete-absence and unavailable outcomes;
- source-specific retry/no-replay, restart, quarantine and D01 operator handoff;
- named positive, negative, fault, concurrency and recovery tests;
- exact commit SHA and successful required CI runs for the tested head.

## 7. Cross-domain decision coverage — bounded approvals only

| Domain / evidence | Actual disposition and exact scope | What remains open for W1 |
|---|---|---|
| D01 EC-01–EC-04 | `D01-W1-EC01-EC04-001`: ACCEPT-WITH-CONDITIONS for operational handling objectives only | No accepted generic D01 state model, trusted incident/notification creation, runtime state machine, severity/retry/retention thresholds or production runbook |
| D01 EC-05–EC-11 | `D01-W1-EC05-EC11-001`: ACCEPT-WITH-CONDITIONS for operational handling objectives only | Concrete source/sink/ack mapping, exact fault evidence, actual exception channel and AD-040 challenge remain conditions |
| D01 EC-12 | `D01-W1-EC12-001`: ACCEPT-WITH-CONDITIONS for F-01/F-02 only | Does not cover all EC-12 paths; trusted exception creation/alert delivery remains unimplemented |
| D04 EC-01–EC-04 | `D04-W1-EC01-EC04-001`: ACCEPT-WITH-CONDITIONS for records/provenance/minimization objectives | Sensitivity, record ownership, retention, legal hold, deletion, historical-read/export and access-review policy remain open |
| D04 EC-05–EC-11 | `D04-W1-EC05-EC11-001`: ACCEPT-WITH-CONDITIONS for records/provenance objectives | Lifecycle policy values/permissions, complete source mapping, sink durability, history completeness and recovery independence remain open |
| D04 EC-12 | `D04-W1-EC12-001`: bounded records/knowledge remit only | No retention, legal hold, deletion or historical-read permission approval |
| D04 EC-08 ToolBroker | `D04-W1-EC08-002`: ACCEPT-WITH-CONDITIONS for the single `tia.tool.invoke` Foundation source record | Does not define the 22 TIAApplication actions, universal immutable fields, event identity preimage, general bounds or lifecycle rules |
| D04 EC-08 TIAApplication | `D04_W1_EC08_TIA_COMMERCIAL_APPLICATION_AUDIT_PROVENANCE_PROPOSAL_2026-12-09.md`: PROPOSAL / NOT ACCEPTED | Field-by-field source provenance, read-after-access, transaction/external-effect separation and minimization have not received a bounded D04 decision for this producer |
| D05 EC-08 TIAApplication | `D05-W1-EC08-001` plus `D05-W1-FND062-001`: 22 exact TIAApplication action values have FOUNDATION_ONLY policy disposition | Does not approve any unlisted/dynamic value; no technical conformance, typed ack or sink acceptance |
| D05 FND-061 ToolBroker | Exact actor/effect branches only; role-only `role_id` remains UNKNOWN / NOT_PROVABLE | No generic actor equivalence, typed non-human actor schema or live witness mapping |
| Architecture/Security D02 | `ARCHSEC-W1-D02-001` review of five design semantics accepts them for continued planning with conditions; later Owner-led current-main challenge of PR #1286 + #1288 records D02 NOT CROSS-DOMAIN ACCEPTED | R1–R8 remain open, including source identity, field allowlist, transaction-owner binding, begin ambiguity, restart recovery, conflict preservation, exact absence proof and source/stream isolation |
| Architecture/Security cross-class | `ARCHSEC-W1-CROSS-CLASS-ENVELOPE-001`: REVIEWED-WITH-BLOCKERS | Source coverage, actor/scope binding, denial preservation, durable append, complete history, trusted incident creation, records lifecycle, independent failure domains remain open |
| AD-040 | NOT ASSIGNED / NOT STARTED in the reviewed D01 draft and cross-class review | No independent assurance or certification claimed |

### 7.1 Current-main TIAApplication action delta

The current-main file `src/tia/application.py` was re-fetched at blob `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5` (624 lines). It contains 26 `self._audit(...)` call expressions. The 22 exact TIAApplication action values covered by D05 FND-062 remain the only values with the bounded FOUNDATION_ONLY policy disposition.

The current source additionally emits a conditional action expression at line 601:

- `tia.operational_analysis.run`
- `tia.operational_analysis.reuse`

Neither exact value is listed in D05-W1-EC08-001 or D05-W1-FND062-001. They are therefore UNKNOWN / NOT_PROVABLE for D05 policy classification and must not inherit approval from `tia.analysis.run`. The authorization permission checked by the method is `tia.analysis.run`, but the audit action is the separate `tia.operational_analysis.*` value. The audit records an `operational_assessment` resource and its assessment ID. Keep those facts distinct.

Other nearby strings are also separate: `tia.rfq.submit` is an authorization permission key; `tia.rfq.dispatch` is the EC-03 ApprovalRequest action; neither is the TIAApplication Foundation audit action `tia.rfq.submit_for_approval`. `tia.tool.invoke` is the separate ToolBroker Foundation producer, not a TIAApplication helper action.

**Required closure:** D05 must issue an exact disposition for the two operational-assessment action values (or explicitly exclude them from the witness schedule while retaining their Foundation source record). Until then, keep them UNKNOWN. No wildcard or semantic inheritance is permitted.

### 7.2 D02 status reconciliation

The 9-Dec Architecture/Security review of the five D02 semantics accepted the design direction for continued planning only. It did not accept the later consolidated PR #1286 plus PR #1288 adapter findings. The 10-Dec Owner-led current-main challenge explicitly records D02 as NOT CROSS-DOMAIN ACCEPTED and lists R1–R8 as OPEN. Therefore the existence of the earlier five-semantic review must not be represented as approval to implement the four SQLite corrections. The adapter findings remain the exact worklist; implementation remains held pending the applicable D02/D04/D05/D01 and Architecture/Security disposition.

### 7.4 D02 SQLite reference-adapter current-main evidence

The current-main re-fetch confirms the source blobs still match the 10-Dec bounded adapter review:

| File | Current-main blob SHA | Role |
|---|---|---|
| `src/group_foundation/audit_contract.py` | `0576d4954340b96d5e15b2e4ba009988ff2a6a6d` | V1 envelope, identity, typed receipt and exact-lookup value objects |
| `src/group_foundation/audit_adapters.py` | `0edd3b406f2d3957500d134bee7847644c6185cc` | in-memory and SQLite reference adapters |
| `tests/test_foundation_audit_contract.py` | `2c49cce87fbd9066d2122d0d6693436b6b861bee` | value-object validation |
| `tests/test_foundation_audit_adapters.py` | `f5352c1fc346fd90b974e9c9a292edd95b914718` | adapter identity/transaction/lost-ack/concurrency/exact-read tests |

The four previously recorded implementation gaps remain present in the current source and are not inferred from a stale PR description:

1. `BEGIN IMMEDIATE` failure returns REJECTED without proving exact identity absence; an earlier attempt may already have committed.
2. An append error inside a caller-owned transaction can return UNKNOWN without retaining `transaction_ref` or staged identity registration, leaving the owner without the normal staged resolution path.
3. `resolve_staged` depends on process-local `_staged_by_transaction`; a new adapter instance cannot resolve a persisted staged receipt after restart.
4. `FOUND_CONFLICT` during staged resolution is collapsed into `AppendDisposition.REJECTED`, losing the typed integrity-conflict signal at the receipt boundary.

Existing positive tests remain valuable and should be retained. The bounded review already covers same-identity/same-content, conflict lookup, commit/rollback, lost standalone/outer-UoW commit acknowledgement, concurrency and standalone persistence after connection reopen. The missing integrated probes are specifically: locked begin with an already durable exact event; caller-UoW append error plus resolution after commit/rollback; adapter restart with a previously staged receipt; and staged conflict propagation/quarantine.

The review also identifies two contract-level decisions beyond those four code gaps: bind transaction references to the actual UoW owner/connection rather than trusting an arbitrary string, and define adapter-specific proof for `NOT_FOUND_COMPLETE`. These must be resolved before the correction is considered conformant. SQLite remains reference-only; the in-memory adapter remains a conformance double.

### 7.3 D01/D04 status reconciliation

The bounded D01 and D04 EC-class reviews are usable decisions within their stated remits. They do not accept the consolidated D01 draft as a generic operational state machine and do not accept the TIAApplication D04 provenance proposal. Preserve the source-specific D04 ToolBroker decision separately from the TIAApplication proposal. No retention, legal hold, deletion, export, historical-read permission, severity, paging, retry-count, RTO or RPO value is inferred.

## 8. Next integrated W1 work sequence

1. Obtain fresh Architecture/Security disposition on the exact PR #1286 proposal together with PR #1288's concrete adapter findings.
2. Complete D01/D04 cross-domain decisions at the correct scope; do not widen existing conditional decisions.
3. Complete D05 source/callsite/actor/scope/source mapping and expand the 11 alternate-port population without collapsing distinct event models.
4. After the contract semantics are accepted, implement the four SQLite reference-adapter corrections and their focused fault/restart tests as one coherent adapter conformance batch.
5. Run the integrated Foundation audit contract, TIA source-path and enterprise acceptance suites once the batch is complete; attach exact-head evidence and unresolved defects.
6. Migrate no producer and do not start W2 until all applicable W1 criteria and independent gates are accepted.

## 9. Phase and authority status

W0 remains ACTIVE / NOT CLOSED. W1 / Issue #521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED. This inventory does not authorize TIA production integration, live providers, paid usage, external outreach, Telegram dispatch, deployment or production cutover.

## 10. Current-main delta — operational assessment audit actions (12 December 2026)

**Revalidation basis:** `main` at `298d551de3e6c2eb998dfac44131bd2e618e6170` (branch comparison base observed during this pass). The current `src/tia/application.py` blob remains `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5`.

### Exact source path

- Public application method: `TIAApplication.run_operational_assessment_as` in `src/tia/application.py`.
- Authorization: `_authorize_business(context, "tia.analysis.run", business_id)`; this is the permission check, not the audit action.
- Transaction boundary: the method enters `self.foundation.repository.transaction()`, calls `self.operational_assessment.assess(...)`, then emits one Foundation helper audit call before leaving the transaction.
- Exact conditional audit action:
  - `tia.operational_analysis.reuse` when `result.reused` is true.
  - `tia.operational_analysis.run` otherwise.
- Audit resource: `operational_assessment`; resource reference: `result.record.assessment_id`; scope argument: `business_id`.
- Service semantics: `OperationalAssessmentService.assess` reuses the latest record when module fingerprints are unchanged; otherwise it creates a new version and reports changed modules. The persisted record includes request ID, exact request scope, version, assessed timestamp, sorted inputs/results and fingerprints.
- HTTP caller: `POST /api/v1/tia/requests/{request_id}/operational-assessments` in `src/ai_group_api/tia_requests.py`; route converts payload inputs, invokes the application method and returns assessment ID/version/reused/changed modules/results. Route is registered only when the operational-assessment service is configured.

### Test evidence actually found

- `tests/test_tia_operational_assessment_orchestration.py` covers persistence/versioning, unchanged-input reuse, module-local reassessment, history round-trip, and business boundary. It tests the service directly; it does not exercise the Foundation audit helper or assert either audit action.
- `tests/test_api_tia_requests.py` composes the API/application/service/repository path on a shared in-memory SQLite connection and contains the operational-assessment HTTP route coverage. This is a test composition, not proof of production composition or durable production transaction ownership.
- The existing `tests/test_tia_application.py` authorization tests cover other TIA helper actions; no operational-assessment audit assertion was identified in the inspected test file.

### Classification and closure

Both exact audit action values remain **UNKNOWN / NOT_PROVABLE** under D05: neither is one of the 22 exact FND-062 values. Do not inherit the `tia.analysis.run` permission classification. The source mapping above narrows the technical evidence gap; it does not create D05 approval, D04 provenance acceptance, D02 transaction acceptance, or producer conformance. Required closure remains an exact D05 disposition (or explicit exclusion from the witness schedule while preserving the Foundation source record), followed by the applicable D04/D02/D01 and Architecture/Security decisions.

### Baseline correction note

The initial inventory header's recorded baseline was stale by the time of this revalidation. The authoritative base for the present branch comparison was `298d551de3e6c2eb998dfac44131bd2e618e6170`; the inventory's original `cb6671b...` value is retained above solely as historical provenance.
## 11. D01 EC-02 denial append failure — operational-channel source mapping (12 December 2026)

**Current-main source:** `src/group_foundation/scoped_access.py` blob `65e91f792ca0666064f9faedc876c2edf404b035`; `tests/test_scoped_access_control.py` blob `52aece8261fb99987c4311f58c9670e13f14dfd5`.

- `ScopedAccessMixin.require_scope` routes observed denial branches through `_audit_scope_denial` and `_append_denial_audit` before raising the original `AccessDeniedError` or `RecordNotFoundError`.
- `_append_denial_audit` wraps append in the repository transaction, catches append exceptions, logs only a fixed message, `failure_code=authorization_denial_audit_append_failed` and exception type, and suppresses logger-handler exceptions.
- `AccessController` inherits the same mixin; its observed legacy Business authorization denial/missing-target branches use the same helper. The current behavior preserves the caller-visible denial when audit append or local diagnostic logging fails.
- Focused tests include `test_denial_audit_append_failure_preserves_scoped_access_denial_and_emits_safe_diagnostic`, `test_missing_scope_audit_append_failure_preserves_record_not_found`, `test_legacy_business_denial_audit_append_failure_preserves_record_not_found`, and `test_logging_failure_does_not_replace_primary_scoped_denial`. These prove representative denial preservation and safe local diagnostic fields, not durable exception handling.
- The helper does not create an incident, internal notification or independent witness record. The D01 EC-02 gap review records no trusted incident-create method in `IncidentApplicationService`, no trusted notification-create method in `InternalNotificationService`, and prohibits bypassing those application boundaries via low-level inbox/incident writes.
- The existing SLA incident handler is source-specific and is not a generic authorization/audit-failure channel. No generic exception event or queue may be inferred.

**Operational conclusion:** preserve the authorization outcome as DENIED/NOT_FOUND; track denial-event delivery separately as UNKNOWN / NOT_PROVEN. The fixed local diagnostic is best-effort only and is not an incident, alert, acknowledgement or on-call signal.

**Decision boundary:** D01 Option A (trusted exact-scope incident/notification creation) is recommended in the gap-review document for design review only, NOT ACCEPTED. It requires D01/D02/D05/D04 and Architecture/Security decisions, trusted source identity, exact permission and scope rules, same-identity conflict behavior, transaction/recovery tests. No implementation or new event schema is authorized by this mapping.
## 12. FND-001–FND-077 current-main source/line revalidation (12 December 2026)

**Baseline:** `main` = `298d551de3e6c2eb998dfac44131bd2e618e6170`. D05 row schedule blob: `c66cfc08307fe747ab5e73073178adce2156b6b3`. The 77 rows resolve to 21 source files. Current line numbers below are the actual `AuditEvent(...)` constructor positions observed in each current-main file (FND-062 is the TIAApplication helper constructor); they may differ from historical D05 line references.

| D05 rows | Current source file | Current-main blob SHA | Constructor line(s), in row order |
|---|---|---|---|
| FND-001–011 | `src/group_foundation/access_control.py` | `67bdb1cce24642e6f7e2071e45376afb3b902f13` | 136, 151, 160, 169, 178, 186, 195, 207, 223, 238, 247 |
| FND-012–017 | `src/group_foundation/permission_governance.py` | `8a7d16a323c36a2923b17438442196d9e66d37ff` | 57, 87, 109, 142, 187, 205 |
| FND-018–027 | `src/group_foundation/approval_workflow.py` | `a7372990c0674e15e228c0479c42801a86ba39ed` | 71, 137, 211, 236, 274, 319, 326, 348, 379, 437 |
| FND-028–031 | `src/group_foundation/scoped_access.py` | `65e91f792ca0666064f9faedc876c2edf404b035` | 150, 241, 269, 288 |
| FND-032–033 | `src/group_foundation/request_boundary.py` | `c2849cd7aa149527340b4f8b699201f785835a39` | 86, 99 |
| FND-034–035 | `src/group_foundation/workforce_identity.py` | `14253c06b6bb19da29ac8a148b111705a7d58a28` | 69, 76 |
| FND-036–054 | `src/group_foundation/application.py` | `222590f30a1e7f61f5344c4ec3842dd8cc656ad2` | 161, 176, 200, 220, 239, 263, 282, 379, 438, 458, 477, 510, 535, 575, 583, 612, 968, 1023, 1042 |
| FND-055 | `src/group_foundation/governance.py` | `74f530364dffee027d72f3225966814066502d2e` | 253 (shared `_audit` helper constructor; D05 caller set remains bounded to four exact callers) |
| FND-056–057 | `src/group_foundation/evidence.py` | `7e6378694d65ee288cbf1e8949860f31e508e572` | 231, 324 |
| FND-058–059 | `src/group_foundation/sod_policy_registry.py` | `f060886ad868a4b08a355a0d12f81fb5ef4e158b` | 141, 210 |
| FND-060 | `src/group_foundation/registry_service.py` | `f18607ac2a0b011de6d149deced1ea7492acd92a` | 18 (shared helper; only D05-bounded resource set applies) |
| FND-061 | `src/tia/agents/audit_sink.py` | `e9c66bb7acf0f890dd1426b55e566ae38d01b50e` | 71 |
| FND-062 | `src/tia/application.py` | `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5` | 107 (helper constructor); 26 `_audit` call expressions are helper fan-in, not additional constructors |
| FND-063–064 | `src/tia/agents/reconciliation_outbox.py` | `7220b6e62d7280fcc42f24f9e54b898191a4f30a` | 53, 142 |
| FND-065 | `src/tia/agents/model_usage_audit.py` | `a6f13df53bcc372b21ebbf36ccc104c6a2763a85` | 220 |
| FND-066–069 | `src/group_operating_systems/catalog/approval_application.py` | `3c44bb503c2c163e1302cc582ec2cc42545e6cdc` | 422, 476, 488, 540 |
| FND-070–073 | `src/group_operating_systems/strategy/venture_task_binding_application.py` | `daa45f3b67f0599a87b8a233b657829741c13f34` | 342, 397, 415, 432 |
| FND-074 | `src/group_operating_systems/strategy/company_provisioning.py` | `d50b3d5de8879b21477eff49d9228bf5c8f3b9e3` | 415 |
| FND-075 | `src/group_operating_systems/workforce/company_factory_fit_service.py` | `109f110944a35aa6dec5ec5f3374ba97f592edcf` | 189 |
| FND-076 | `src/group_operating_systems/strategy/company_factory_owner_decision.py` | `e253ce9152e27d1343473a765b38955c29b98120` | 272 |
| FND-077 | `src/group_operating_systems/strategy/company_factory_workforce_preparation.py` | `961edcb34d86a9f4e70af660e32d993d37c3ab32` | 469 |

**Count reconciliation:** ordered constructor positions sum to 77 rows across 21 files. This confirms the bounded source-location census at this `main` SHA; it does not prove that no alternate producer, dynamic constructor or uninspected composition exists outside the D05 schedule.

## 13. Test-suite mapping — evidence pointers, not row-level conformance

These are current-main test files identified as relevant source-family evidence. File-level association does not prove every row is asserted, nor production composition, typed acknowledgement, exact-event read-back, restart recovery or independent witness receipt.

| Source family / D05 rows | Relevant test files identified | Coverage boundary |
|---|---|---|
| AccessController and scoped access (FND-001–011, FND-028–031) | `tests/test_scoped_access_control.py`; `tests/test_postgres_foundation_workforce_repository.py`; `tests/test_operations_tool_adapters.py` | Positive grant/revoke, scoped authorization, representative denial append failure and transactional adapter cases; not a complete row-level witness map. |
| Permission/role governance (FND-012–017) | `tests/test_role_permission_registry.py`; `tests/test_decision_policy_governance.py` | Relevant registry/governance tests located; exact per-row append-failure and read-back assertions need line-level confirmation. |
| Approval workflow (FND-018–027) | `tests/test_approval_workflow.py`; `tests/test_postgres_foundation_workforce_repository.py` | Positive approval/workflow evidence; no inference that each transition has D02 receipt/recovery probes. |
| Request boundary and identity lifecycle (FND-032–050) | `tests/test_request_boundary.py`; `tests/test_trusted_identity.py`; `tests/test_identity_lifecycle.py`; `tests/test_session_administration_atomicity.py` | Authentication/session/identity families found; identity namespace, external identity, session transaction and exact event recovery remain separate questions. |
| Evidence and audit-history helper (FND-051–052, FND-056–057) | `tests/test_evidence_registry.py`; `tests/test_session_administration_atomicity.py` | Evidence lifecycle and audit-history read tests found; EC-05 exclusions remain exclusions from this witness schedule, not from native controls. |
| Workforce SoD and governance (FND-053–055, FND-058–060) | `tests/test_foundation_sod_policy_registry.py`; `tests/test_foundation_sod_sqlite_integration.py`; `tests/test_decision_policy_governance.py`; `tests/test_foundation.py`; `tests/test_registry_owner_write_atomicity.py`; `tests/test_sqlite_persistence.py` | SoD/decision-policy/registry families identified; shared helper dynamic resource sets and exact caller completeness remain bounded by separate D05 reviews. |
| TIA tool invocation (FND-061) | `tests/test_tia_foundation_audit_sink.py`; `tests/test_tia_foundation_authorizer.py` | Direct sink tests exist; no integrated ToolBroker→concrete sink test identified for append rejection, append-then-error, outer rollback and lost acknowledgement. |
| TIA application audit (FND-062) | `tests/test_tia_application.py`; `tests/test_tia_operational_assessment_orchestration.py`; `tests/test_api_tia_requests.py` | 26 helper calls fan into one constructor. Two operational-assessment actions remain UNKNOWN / NOT_PROVABLE and are not proven by the service orchestration tests. |
| Provider reconciliation/model usage (FND-063–065) | `tests/test_tia_postgres_model_usage_audit.py` plus provider usage/reconciliation test families | Model-usage relay coverage identified; exact test path/assertion map for both reconciliation outboxes remains NOT MAPPED. |
| Catalog approval and venture task binding (FND-066–073) | Relevant source modules confirmed; matching test paths not reliably identified in this bounded search | **NOT MAPPED** — search absence is not proof of absent tests. |
| Company Factory (FND-074–077) | `tests/test_strategy_company_provisioning.py`; additional exact row-level tests NOT MAPPED | Provisioning suite identified; workforce fit, Owner decision and workforce preparation assertions need explicit mapping. |

**Next closure pass:** inspect exact assertions and caller composition for NOT MAPPED families; add row-level test names/line ranges and classify each test as direct producer, service, adapter, persistence, recovery or integration evidence. No row is upgraded to CONFORMANT by this index.

## 14. Exact test assertion follow-up for previously unmapped source families (12 December 2026)

Current-main test files were reopened and inspected. The following narrows earlier NOT MAPPED labels without overstating the evidence:

| D05 rows | Test source (current-main blob SHA) | Exact assertions observed | Remaining boundary |
|---|---|---|---|
| FND-066–069 | `tests/test_catalog_approval_application_service.py` — `d45185bc416c112a1bd44aad7379552c9a849ce6` | `test_create_binds_exact_package_scope_and_audits` checks one Foundation audit row; `test_audit_failure_rolls_back_case_and_transition_event` checks rollback of case, domain event and audit; `test_read_requires_scoped_permission_and_is_audited` checks scoped read and audit count; `test_transition_append_then_error_rolls_back_case_version_events_and_foundation_audit`; `test_get_read_audit_append_then_error_rolls_back_audit_and_blocks_response`; `test_events_read_audit_append_then_error_rolls_back_audit_and_blocks_response`. | Good shared-transaction/append-failure evidence for create/read/transition path. The inspected assertions do not individually enumerate every exact `catalog.approval.*` action/outcome nor prove D02 typed acknowledgement or recovery. |
| FND-070–073 | `tests/test_venture_task_binding_application.py` — `0a17d0edf7a874f90a412fe2050c6ce8f82234e9` | `test_create_persists_exact_proposal_and_foundation_audit`; `test_review_requires_resolved_independent_reviewer_and_persists`; `test_audit_failure_rolls_back_proposal_and_review_writes`; `test_list_for_plan_requires_read_permission_and_is_audited`; `test_repositories_must_share_foundation_transaction_connection`. | Establishes proposal/review/read workflow, audit persistence/count and rollback behavior. The inspected tests do not establish a per-action assertion for all four D05 rows, exact-event read-back after restart or independent witness receipt. |
| FND-075 | `tests/test_company_factory_d09_assessment_service.py` — `7a2db1ba0f1c1cf2cfb748e29637cd2626706b98` | `test_assessment_composes_all_gates_and_persists_snapshot_and_audit` asserts one audit event and resource ID `FIT-1`; failure tests assert no snapshot/audit on assessment or persistence failure. | Does not assert the exact action `company_factory.workforce_fit.assess`, actor/scope fields or D02 acknowledgement/read-back. This is direct service-level audit presence evidence, not full row conformance. |
| FND-076 | `tests/test_strategy_company_factory_owner_decision.py` — `cda56da82331d8571fb51372de2cc27d60b90197` | The inspected scenario asserts the approval-request audit outcome sequence `draft/submitted/reviewed/approved` and verifies no registry/grant/identity/legal-entity side effect. | It does not directly assert the separate `company_factory.owner_decision.create` Foundation event's action/actor/scope. |
| FND-077 | `tests/test_strategy_company_factory_workforce_preparation.py` — `a8427c913b980a78b18ce29eb0f576e906f306a2` | `test_duplicate_preparation_is_rejected_without_second_audit_write` checks that duplicate preparation does not add another audit row. | No exact assertion for the first `company_factory.workforce_preparation.create` event fields was found in the inspected file. |
| FND-074 | `tests/test_strategy_company_provisioning.py` — `9f8daaa4ee4caeacc846773b4ad8a600064e38ff` | Asserts exact event ID, actor, action, resource, scope, outcome, reason, occurred_at and correlation ID; includes append rejection, append-then-error and nested savepoint rollback tests. | Strong source-family transactional evidence; SQLite reference test only and does not prove production adapter composition, typed D02 receipt or independent witness. |

**Test-mapping status update:** catalog approval and venture task binding are no longer wholly NOT MAPPED; their exact test files and named scenarios are now identified, with the above limits retained. Company Factory workforce fit is partially mapped. FND-076/FND-077 still lack direct action/field assertions in the inspected tests. No policy or conformance status is upgraded.

## 15. D02 R1–R8 consolidated decision docket (12 December 2026)

**Authority/status:** Current-main Owner-led review `docs/implementation/W1_D02_OWNER_LED_CURRENT_MAIN_REVIEW_2026-12-10.md` blob `2ebf92d4a61c54d3a7ca34fe98a0213fa860c44b` explicitly records **D02 NOT CROSS-DOMAIN ACCEPTED** and no authorization for runtime correction, producer migration, schema/API change or production use. The earlier bounded Architecture/Security review of five semantics is not a blanket acceptance of the four SQLite fixes. The current adapter sources remain `audit_contract.py` blob `0576d4954340b96d5e15b2e4ba009988ff2a6a6d` and `audit_adapters.py` blob `0edd3b406f2d3957500d134bee7847644c6185cc`; adapter test blob `f5352c1fc346fd90b974e9c9a292edd95b914718`.

| D02 item | Concrete current evidence / gap | Decision question to close | Minimum proof before implementation |
|---|---|---|---|
| R1 — stable source identity | V1 identity is `(source_system, source_event_id)`, but envelope contract does not establish how each producer obtains/persists a durable transition ID before first append. Current direct producer constructors often generate random IDs at append time. | For each accepted source family, what authoritative source transition ID or durably persisted opaque ID is used, who owns its namespace, and how is it reused on retry/restart? | Producer-specific identity and persistence map, versioned derivation/preimage if used, retry/restart reuse tests. No universal hash/derivation assumed. |
| R2 — immutable fields and versioning | Canonical serialization includes all V1 fields and ordered provenance refs, but required strings have no full grammar/length/byte bounds; timestamp grammar and enterprise field classification/allowlist remain open. | Which fields are allowed per source class, how are identifiers/timestamps bounded and canonicalized, and what are version compatibility rules? | D04 field purpose/classification/allowlist decisions, canonicalization/bounds, prohibited-payload tests. |
| R3 — transaction owner binding | SQLite caller-owned path accepts a non-empty string `transaction_ref`; the string is not intrinsically bound to the actual UoW owner/connection. | What typed owner/connection capability binds the adapter to the exact caller UoW and lifecycle? | Owner-bound transaction reference, same-connection composition tests, rejection of forged/cross-UoW references. |
| R4 — begin/commit ambiguity | Standalone SQLite `BEGIN IMMEDIATE` failure currently returns REJECTED without first proving exact identity absence; a prior attempt may already have committed. | Must a begin/availability failure return UNKNOWN unless exact same-identity absence is authoritatively proven? | Fault test: durable exact event already exists, later begin fails; receipt must not falsely claim REJECTED. |
| R5 — staged receipt restart | Staged receipt registration is process-local in `_staged_by_transaction`; a new adapter instance cannot resolve the receipt even if owner retained it and row is durable. | Does the outer owner durably persist authenticated transaction outcome/receipt and reconcile by exact read-back after restart, or is the contract explicitly narrower? | Adapter restart test using persisted receipt and exact identity/content read-back, or accepted explicit non-restart-safe limitation. |
| R6 — conflict preservation | `resolve_staged` maps `FOUND_CONFLICT` to `AppendDisposition.REJECTED`, losing the typed integrity-conflict distinction. | How is FOUND_CONFLICT preserved through receipt resolution and routed to hold/quarantine/escalation? | Typed conflict result that cannot be mistaken for ordinary rejection; staged and standalone same-identity/different-content tests. |
| R7 — exact absence proof | SQLite uses `BEGIN IMMEDIATE` and exact primary-key lookup; in-transaction/SQLite errors return UNKNOWN. The generic enum itself carries no snapshot/completeness token or adapter-specific proof. | What exact evidence allows each adapter to assert NOT_FOUND_COMPLETE, especially for remote/replicated/partitioned stores? | Adapter-specific authoritative partition/snapshot/consistency proof and tests for lag, unavailable partitions and rollback/anti-rollback boundaries. |
| R8 — producer/stream map | 77 direct constructors now have bounded current-main source/line map; two TIA operational-assessment action values remain UNKNOWN; 11 injected/alternate ports remain separate and require their own mapping. | What is the accepted exhaustive source-family boundary, including helper fan-in, injected ports, actor/scope, transaction, sink and policy eligibility? | Close the 77 row-level evidence matrix, exact D05 disposition for the two TIA actions, and a separate row for each of the 11 injected ports; reconcile with D04/D01 and Architecture/Security. |

### D02 adapter test coverage already present (do not mistake for closure)

Existing adapter tests cover normal append/readback, same-identity idempotency/conflict lookup, caller-owned staged commit/rollback, lost commit acknowledgement with exact readback, unknown readback retry, concurrent same-identity append, connection reopen, and some transaction-reference mismatch cases. These are useful reference-adapter tests. The following remain unproven or specifically deficient in current code/test evidence:

1. Begin failure with an already durable exact event does not prove absence, yet current standalone path returns REJECTED.
2. Caller-owned `_insert_or_compare` SQLite error returns UNKNOWN without retaining `transaction_ref` or staged identity registration; no durable outer-owner resolution path is established.
3. New adapter instance has no process-local staged registration and cannot resolve a persisted staged receipt.
4. Staged FOUND_CONFLICT is collapsed to REJECTED.
5. A non-empty string transaction reference is not an authenticated UoW owner/connection binding.
6. Adapter-specific NOT_FOUND_COMPLETE proof is not generalized beyond the SQLite reference behavior.

### Execution rule

Keep the four adapter corrections and all producer migration blocked until the applicable D02/D04/D05/D01 and Architecture/Security dispositions are recorded. Continue source/test mapping, design questions and evidence collection that do not change runtime semantics. No D02 answer is inferred from the merged PR #1286/#1288, earlier conditional review, or this docket.

## 16. Eleven injected/alternate audit ports — current-main source and test index (12 December 2026)

**Separate population:** these 11 Protocol ports are not included in the 77 direct Foundation constructor count and are not automatically Foundation AuditEvent producers. Source evidence is cross-checked against `W1_D02_11_AUDIT_PORTS_CURRENT_MAIN_REVALIDATION_2026-12-10.md` blob `8670b033146babf511162d499af2947166ab6075`. Exact policy boundaries from that review are retained; no event-class expansion is made.

| Port | Current-main source blob SHA / observed call sites | D05 treatment in bounded review | Test composition paths found |
|---|---|---|---|
| WorkloadExchangeAuditSink | `src/group_foundation/cloud_run_workload_identity.py` — `0a5120bf9f726c5257b26eb48a3d0546d1c41aab`; 94, 98 | DEFERRED; candidate EC-01 only, not included | `tests/test_cloud_run_workload_identity.py`; `tests/test_cloud_run_workload_credential_contract.py` |
| TaskCreationAuditSink | `src/group_operating_systems/tasks/application.py` — `2d652033d4912df49e74ef11fde19a5a1aaccc5f`; 140 | NOT INCLUDED in EC-07 | `tests/test_task_creation_application_service.py`; `tests/test_d01_integrated_task_cycle.py`; `tests/test_venture_approved_draft_task_creation.py` |
| TaskTransitionAuditSink | `src/group_operating_systems/tasks/lifecycle_application.py` — `9dc9acd6febd6756287374d23ed0a5564cf0b6d2`; 275 | NOT INCLUDED in EC-07 | `tests/test_task_lifecycle_application_service.py`; `tests/test_human_talent_registry.py`; `tests/test_agent_capability_registry.py`; `tests/test_d01_integrated_task_cycle.py` |
| TaskOutputAuditSink | `src/group_operating_systems/tasks/outputs.py` — `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7`; 459, 488, 523, 595 | INCLUDED only for the five existing EC-07 actions: `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` | `tests/test_task_output_application_service.py`; `tests/test_d01_integrated_task_cycle.py` |
| HandoffAuditSink | `src/group_operating_systems/tasks/handoffs.py` — `b1860c57960071768e44302a75c53e3751382bb0`; 636, 747 | NOT INCLUDED in EC-07 | `tests/test_task_handoff_workflow.py`; `tests/test_d01_integrated_task_cycle.py` |
| OperationsReadAuditSink | `src/group_operating_systems/operations/query_service.py` — `649ada575315dbc04788b035af626cb7d03544d3`; 131 | NOT INCLUDED in EC-07 | `tests/test_operations_query_service.py` |
| EvaluationRunAuditSink | `src/group_operating_systems/evaluation/runner.py` — `25151f43578f9f6078c297d8c17547d5caec88f0`; 369, 380, 458 | NOT INCLUDED in EC-07 | `tests/test_department_evaluation_runner.py`; `tests/test_d01_all_suite_evaluation_acceptance.py` |
| TalentProfileAuditSink | `src/group_operating_systems/hr/service.py` — `826d8015e238a22014f975dfd3c834bb3babfc3`; 117, 148, 173, 199 | UNCLASSIFIED | `tests/test_human_talent_registry.py` |
| AgentCapabilityProfileAuditSink | `src/group_operating_systems/workforce/agent_service.py` — `9855622383a8646723cc5b56a3fe67db87760f4c`; 108, 137, 162 | UNCLASSIFIED | `tests/test_agent_capability_registry.py` |
| TalentMatchAuditSink | `src/group_operating_systems/hr/matching.py` — `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4`; 281, 301, 313 | UNCLASSIFIED | `tests/test_human_talent_registry.py` |
| AgentCapabilityMatchAuditSink | `src/group_operating_systems/workforce/agent_matching.py` — `e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d`; 217, 237, 250 | UNCLASSIFIED | `tests/test_agent_capability_registry.py` |

### Cross-port evidence boundary

- The test paths above prove only that test compositions exist; they do not prove production construction or hosted dependency injection. The bounded exact constructor searches returned test compositions only. Record production wiring as **UNKNOWN / NOT IDENTIFIED BY BOUNDED SEARCH**, not globally absent.
- Actor fields are not interchangeable: principal, employee, workload subject, role and agent employee identities require source-specific trusted mapping.
- Scope shapes differ: some ports carry typed Group/Company/Business Scope; Workload Exchange has no scope argument in its audit port; HR profile ports carry Group ID only; EvaluationRunAuditSink has no scope field in the inspected call.
- Several services use a shared transaction for domain repositories but do not verify that the injected audit sink shares that connection. Interface injection alone is not transaction atomicity evidence.
- Workload Exchange has a specific failure-order risk: the broad exception handler includes the successful `issued` audit call and can attempt a second `denied` event after credential issuance if that append raises. Do not treat the second event as proof the credential was not issued.
- TaskOutput is included only for the five exact D05 actions above; its production sink/ack remains UNKNOWN. Other ports keep their existing deferred/not-included/unclassified dispositions.

**Count reconciliation:** 11 injected/alternate ports remain separate from 77 direct Foundation constructors. Their test-path mapping is now explicit; concrete sink composition, source identity, typed acknowledgement, read-back/recovery and independent witness behavior remain open per port.


## 17. EC-02 scoped authorization — exact denial/allow evidence and operational handoff boundary (12 December 2026)

**Current-main evidence baseline:** `main` at `298d551de3e6c2eb998dfac44131bd2e618e6170`. Source/test references below were re-fetched from that exact baseline during this pass.

| Evidence item | Current-main reference | Established fact | Limit / open proof |
|---|---|---|---|
| Shared producer | `src/group_foundation/scoped_access.py` — `65e91f792ca0666064f9faedc876c2edf404b035` | `require_scope` emits FND-028 denial through `_append_denial_audit` and FND-029 allowed event through direct `append_audit`; denial helper preserves the primary denial if append or logger handling fails. | Denial delivery is best-effort; allowed append failure propagates. Neither path has typed receipt or same-event resolution. |
| Legacy Business producer | `src/group_foundation/access_control.py` — `67bdb1cce24642e6f7e2071e45376afb3b902f13` | Observed legacy Business denial branches use the inherited denial helper; allowed event append remains direct. | Raw compatibility actor input is not itself trusted identity proof; caller-specific identity binding remains required. |
| Focused test file | `tests/test_scoped_access_control.py` — `52aece8261fb99987c4311f58c9670e13f14dfd5` | Named tests: `test_denial_audit_append_failure_preserves_scoped_access_denial_and_emits_safe_diagnostic`; `test_missing_scope_audit_append_failure_preserves_record_not_found`; `test_legacy_business_denial_audit_append_failure_preserves_record_not_found`; `test_logging_failure_does_not_replace_primary_scoped_denial`. | Representative paths only. These tests do not establish durable event delivery, typed acknowledgement or production adapter behavior. |
| Scoped grant/revoke fault probes | Same test file | `test_sqlite_scoped_grant_audit_rejection_rolls_back_grant`, `test_sqlite_scoped_grant_append_then_error_rolls_back_grant_and_audit`, `test_sqlite_scoped_revoke_audit_rejection_rolls_back_revocation`, and `test_sqlite_scoped_revoke_append_then_error_rolls_back_revocation_and_audit` exercise mutation/audit rollback in the SQLite reference repository. | These concern grant/revoke mutation transactions, not FND-028/029 authorization evaluation delivery; not production adapter or independent witness proof. |
| D02 authorization characterization | `docs/implementation/W1_D02_EC02_AUTHORIZATION_APPEND_IDENTITY_CURRENT_MAIN_REVALIDATION_2026-12-10.md` — `9d5e22569bf4f7ed26149e1a2609c86619db57e4` | Scoped IDs are fresh UUIDs; legacy IDs include random and `len(audit_events)` forms. Correlation is not event identity. The stored AuditEvent scope is one-level most-specific `scope_key`, not the complete typed Group/Company/Business tuple. | No persisted source transition identity, idempotent retry identity, typed append receipt or exact event-ID read-back. |
| D01 operational-channel review | `docs/implementation/W1_D01_EC02_DENIAL_AUDIT_OPERATIONAL_CHANNEL_GAP_REVIEW_2026-12-10.md` — `9d770b81ded9dc80c4daf5ec356ab5c0812e32b2` | Trusted `IncidentApplicationService` has no create/open method; trusted `InternalNotificationService` has no create method. Low-level registry/inbox writes bypass trusted context/scope controls; SLA incident handler is source-specific and is not a generic exception channel. | Option A (extend trusted application boundaries) is a design-review recommendation only, NOT ACCEPTED. No incident/notification channel is authorized by this mapping. |

### Exact residual tests and semantics

The bounded current-main review did not identify:
1. A legacy Business `AccessController.require` append-failure test where the Business exists and the primary result is `AccessDeniedError` (the existing legacy fault test exercises missing Business / `RecordNotFoundError`).
2. An allowed-path append-failure test for either `require` or `require_scope`.
3. Append-then-error, lost-commit-acknowledgement or exact same-event read-back tests for these authorization producers.
4. Stable event-identity, duplicate retry, process-restart or concurrent duplicate tests for these authorization producers.
5. Branch-by-branch exact event-tuple assertions for all eight scoped denial conditions and the allowed event.

These are test-discovery findings, not a mandate to add tests or change runtime semantics before D02 acceptance. The current implementation asymmetry must remain explicit: a failed denial append preserves DENIED/NOT_FOUND while delivery remains UNKNOWN / NOT_PROVEN; an allowed append failure propagates and its commit state may be UNKNOWN.

### Scope and actor provenance constraints

- `require_scope` receives a typed Foundation `Scope`, validates hierarchy, and derives the most-specific resource and single-level `scope_key`. The AuditEvent does not preserve the full typed tuple or historical parent-child proof.
- `actor_id` is the exact method argument. A Foundation trusted-context wrapper may resolve it to an employee ID, but a raw compatibility actor, principal ID, worker ID and employee ID must not be conflated.
- Dynamic `permission` is copied to `AuditEvent.action`; the D05 row remains UNKNOWN until exact reachable caller values, active catalogue membership and approved bounded field grammar/length are established.
- FND-028 and FND-029 remain UNKNOWN / NOT_PROVABLE. No producer conformance, witness mapping, D01 operational closure or D02 acceptance is inferred.

**Execution boundary:** source/test/documentation mapping only. No runtime code, tests, schema, permission, API, incident/notification service, provider, credential, key, retention, export or deployment change was made; no application tests were run in this pass.


## 18. FND-012–027 permission governance and approval workflow — exact test witness map (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. Source constructors and focused test files were re-fetched from this baseline in this pass.

### FND-012–017 — Permission governance

- Source: `src/group_foundation/permission_governance.py`, blob `8a7d16a323c36a2923b17438442196d9e66d37ff`; six direct `AuditEvent` constructor/append sites at lines 57, 87, 109, 142, 187 and 205.
- Focused test: `tests/test_role_permission_registry.py`, blob `149d098c4fa7d5f4981b7114ef73e4ba406f9a7d`.
- Named evidence:
  - `test_unknown_business_and_inactive_permission_denials_are_audited` (test starts line 114): asserts the exact caller permission action, target Business ID, denied outcome and fixed reason for missing Business and unregistered permission.
  - `test_role_permission_grant_rolls_back_when_audit_append_rejects` (line 140): append rejection prevents grant persistence and audit row, including after SQLite reopen.
  - `test_role_permission_grant_rolls_back_append_then_error_before_commit` (line 170): append-then-error rolls back grant and audit row across reopen.
  - `test_role_permission_revoke_rolls_back_when_audit_append_rejects` (line 200): rejected audit append preserves active grant.
  - `test_role_permission_revoke_rolls_back_append_then_error_before_commit` (line 237): append-then-error preserves active grant and no revoke event after reopen.
- Supporting registry evidence: `test_authority_rules_persist_across_sqlite_reopen`, `test_permission_requires_owner_mapping_and_active_assignment_scope`, and `test_role_permission_mapping_survives_sqlite_reopen` cover authority/role mapping and persistence, not a full audit receipt protocol.
- Boundary: the inspected fault tests establish SQLite reference transaction rollback for exercised role-permission grant/revoke actions. They do not provide typed D02 acknowledgement, stable producer source identity, exact event-ID read-back, production adapter composition or independent witness receipt. The denial test is representative, not a complete branch-by-branch map of all six source rows.

### FND-018–027 — Approval workflow

- Source: `src/group_foundation/approval_workflow.py`, blob `a7372990c0674e15e228c0479c42801a86ba39ed`; ten direct `AuditEvent` constructor/append sites at lines 71, 137, 211, 236, 274, 319, 326, 348, 379 and 437.
- Focused test: `tests/test_approval_workflow.py`, blob `28007e5d5453bffb5f1c9d1b25c4c48098779464`.
- Named evidence:
  - `test_submit_review_owner_decision_and_audit_trace` (line 156): exercises draft, submitted, reviewed and approved outcomes and checks their ordered audit outcome sequence for one approval request.
  - `test_final_decision_audit_rejection_rolls_back_nested_owner_approval` (line 261): rejection of final-decision append rolls back the nested Owner approval and decision event, including after SQLite reopen.
  - `test_final_decision_append_then_error_rolls_back_nested_approval_and_audit` (line 306): append-then-error similarly rolls back approval and audit after reopen.
  - `test_approval_request_create_append_then_error_rolls_back_request_and_audit` (line 350): create append-then-error leaves no request or event after reopen.
  - `test_approval_request_submit_append_then_error_rolls_back_status_and_audit` (line 384): submit append-then-error preserves draft status and no submit event after reopen.
  - `test_approval_request_review_append_then_error_rolls_back_review_and_audit` (line 423): review append-then-error preserves submitted status, no reviewer identity and no review event after reopen.
  - `test_approval_request_withdraw_append_then_error_rolls_back_withdrawal_and_audit` (line 466): withdraw append-then-error preserves draft status and no withdrawal event after reopen.
  - `test_group_and_company_scoped_approval_requests_preserve_exact_hierarchy` (line 71) and `test_group_scoped_approval_request_survives_sqlite_reopen` (line 124): exercise Group/Company scope shape, hierarchy validation and persisted approval evidence.
  - `test_failed_final_request_update_rolls_back_owner_approval` (line 185): failure updating final request state does not leave an approval or final-decision event.
  - `test_reviewer_rejection_and_requester_withdrawal` (line 212) and `test_requester_cannot_review_and_only_owner_can_make_final_decision` (line 233): exercise rejection/withdrawal and separation of requester, reviewer and Owner authority.
- Boundary: tests strongly exercise caller-owned SQLite transaction rollback and reopen behavior for multiple approval transitions. The ordered audit trace checks outcomes but does not independently assert every source row's exact action, actor kind, complete typed scope, event identity and immutable payload. It does not prove production adapter composition, D02 typed receipt/recovery or independent witness receipt.

### Row-level interpretation

This pass upgrades only test-discovery specificity for FND-012–027: source sites are tied to named test scenarios and exact test start lines. It does **not** mark any row CONFORMANT. Per-row action/actor/scope assertions, complete call-order proof, durable source identity, typed acknowledgement, exact-event read-back, restart recovery under the accepted D02 contract, production sink composition and independent witness remain open where not explicitly demonstrated. No D01/D02/D04/D05 policy disposition is expanded by these tests.

**Execution boundary:** source/test mapping only. No runtime or test code changed; no application tests were run.


## 19. FND-032–035 request boundary and identity lifecycle — exact test evidence and denial-ordering distinction (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. Current-main source/test blobs were re-fetched during this pass.

| D05 row | Source and bounded action | Current-main test evidence | Remaining boundary |
|---|---|---|---|
| FND-032 | `src/group_foundation/request_boundary.py:86`; `identity.authentication.failure` / `authentication_attempt` / identity scope / denied. | `tests/test_request_boundary.py` blob `772629dd87de4ca748a4ee85f941dd110154cfe0`: `test_missing_credential_is_audited_with_request_correlation` (line 308); `test_malformed_provider_claims_are_audited_as_authentication_failure` (line 321); `test_missing_credential_audit_append_rejection_replaces_known_denial` (line 341); `test_verifier_failure_audit_append_rejection_replaces_authentication_error` (line 364). | Explicitly records that append rejection can replace the known authentication denial/error on these request-boundary paths. This differs from the scoped-access denial helper's preserve-primary-denial behavior in §17. No typed acknowledgement or same-event recovery is shown. |
| FND-033 | `src/group_foundation/request_boundary.py:99`; `request.authentication_boundary.denied` / `authenticated_request` / identity scope / denied. | Same test file: `test_untrusted_or_forged_request_context_is_denied` (line 48); `test_context_is_revalidated_before_binding` (line 72); `test_immediate_context_validation_failure_revokes_new_session` (line 281); `test_revoked_session_cannot_reenter_protected_request_boundary` (line 395). | These establish request-context and session-revalidation scenarios, not all exact event fields for every rejection branch, nor D02 acknowledgement/recovery. |
| FND-034 | `src/group_foundation/workforce_identity.py:58`; `access.revoke.identity_lifecycle` / `permission_grant` / Business-derived scope / completed. | `tests/test_identity_lifecycle.py` blob `73cfae1e96546b645aa92a455d39a293333bdd62`: `test_suspension_revokes_all_active_grants_for_employee` (line 152); `test_identity_lifecycle_revoke_append_then_error_rolls_back_status_grant_and_audit` (line 178); `test_identity_lifecycle_terminal_append_then_error_rolls_back_both_audit_events` (line 203). | Demonstrates SQLite reference transaction rollback when lifecycle audit append raises after append. Does not prove a stable source transition ID, typed receipt, production adapter composition or full source-actor/scope metadata contract. |
| FND-035 | `src/group_foundation/workforce_identity.py:65`; `identity.lifecycle.transition` / `principal_identity` / employee-derived identity scope / target status. | Same identity lifecycle test file: `test_identity_lifecycle_and_terminal_revocation_persist` (line 39); `test_planned_and_provisioned_identities_cannot_receive_or_use_grants` (line 74); `test_only_owner_can_change_identity_lifecycle` (line 109); `test_invalid_transitions_and_missing_reasons_are_rejected` (line 116); plus the two append-then-error rollback tests above. | Lifecycle and persistence semantics are exercised; exact event identity/actor/scope tuple and D02 read-back are not proven by the named tests. |

### Supporting trust-boundary suites (not a substitute for row-specific proof)

- `tests/test_trusted_identity.py`, blob `fa6aec99bd32ac13fe3404ef3eb898ce00219fa9`, includes `test_authentication_success_and_failure_are_audited_without_credentials` (line 667), session/binding invalidation and reopen tests, `test_failed_success_audit_rolls_back_new_sqlite_session` (line 882), and `test_success_audit_append_then_error_rolls_back_new_sqlite_session` (line 935). It also records different failure ordering for evidence/history reads: access-audit failure prevents verifier/metadata return, while an audit-history append failure can replace a non-owner denial.
- `tests/test_session_administration_atomicity.py`, blob `afcec34651e1d947a65867594f7407a3e17f0c31`, includes authentication-failure audit commit ordering (line 68), session inventory/reopen (line 100), append-then-error rollback (line 126), bulk/admin/self revocation rollback (lines 150, 177, 195, 222), and an explicit test that audit-history results have no snapshot/completeness receipt (line 297).
- `tests/test_request_boundary.py` includes trusted actor derivation from verified context (line 37), correlation binding (line 60), authorized Business boundary checks (line 166), and trusted Owner writes (line 253).

### Operational conclusion

The current source/test evidence demonstrates **multiple distinct audit failure semantics within the identity trust boundary**. In particular, request-boundary authentication audit append rejection is not interchangeable with scoped-access denial append failure: the former can replace the primary authentication denial/error; the latter is best-effort and preserves the primary DENIED/NOT_FOUND result. Do not normalize either behavior without an accepted D02 contract and the applicable D01/D04/D05/Architecture-Security decisions.

FND-032–035 remain UNKNOWN / NOT_PROVABLE for full producer-to-sink conformance. Supporting suites do not establish production composition, typed append receipt, exact-event read-back, complete history, restart recovery or independent witness receipt. No policy eligibility is inferred beyond the verbatim bounded D05 rows.

**Execution boundary:** source/test/documentation mapping only. No runtime or test code changed; no application tests were run.


## 20. FND-052–055 Owner audit-history, session revocation, registry Owner writes and governance helper — exact test witness map (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. All source and test references below were re-fetched from this baseline.

### FND-052 — Owner audit-history read

- Source: `src/group_foundation/application.py:968` (audit event append) and the facade path at approximately lines 946–970; source blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`.
- Focused tests: `tests/test_trusted_identity.py`, blob `fa6aec99bd32ac13fe3404ef3eb898ce00219fa9`:
  - `test_non_owner_audit_history_access_is_denied_and_audited` (line 827)
  - `test_owner_audit_history_access_is_allowed_and_audited` (line 838)
  - `test_audit_history_append_failure_replaces_non_owner_denial` (line 1072)
- Supporting test: `tests/test_session_administration_atomicity.py` includes `test_audit_history_read_event_commits_before_facade_returns`; the separate A7 reconciliation notes that the history result has no snapshot/completeness receipt.
- Boundary: confirms Owner/non-Owner behavior and append-before-facade return. Append failure replaces the non-Owner denial in this path. The audit event records an access attempt, not successful result delivery or complete history. No cursor/high-water/snapshot completeness proof or read-after-access result binding is established.

### FND-053 — Identity session revocation lifecycle

- Source: `src/group_foundation/application.py:968` session lifecycle revocation append and surrounding `revoke_identity_sessions` path near lines 946–1001; blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`.
- Focused tests: `tests/test_trusted_identity.py`, blob `fa6aec99bd32ac13fe3404ef3eb898ce00219fa9`:
  - `test_session_revocation_invalidates_current_context` (line 403)
  - `test_session_revocation_persists_after_sqlite_reopen` (line 410)
  - `test_owner_can_revoke_another_session_but_non_owner_cannot` (line 438)
  - `test_external_identity_deactivation_revokes_sessions_and_reactivation_does_not_restore` (line 466)
  - `test_binding_deactivation_rolls_back_if_session_revocation_fails` (line 501)
  - `test_suspending_workforce_identity_revokes_all_active_sessions` (line 576)
  - `test_owner_cannot_suspend_or_revoke_own_only_external_identity_binding` (line 590)
  - `test_owner_cannot_suspend_or_revoke_own_only_workforce_identity` (line 615)
- Boundary: lifecycle, authorization and SQLite persistence/rollback are exercised. These tests do not establish a stable transition identity, typed D02 receipt, exact event-ID read-back, production sink composition or independent witness receipt.

### FND-054 — Owner-attributed structural registry writes

- Source: `src/group_foundation/application.py:1023` Owner event append, shared helper at lines 1041–1042, blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`; dynamic caller set must remain separate from the approved eight-resource EC-06 set.
- Focused test: `tests/test_registry_owner_write_atomicity.py`, blob `9fd5dc9fbcfed1447cbd4dd07759ff736ba17393`:
  - `test_failed_owner_audit_rolls_back_registry_record_and_system_event` (line 47): one Group Owner-write append failure rolls back the Group registry record and its preceding SYSTEM `registry.create.group` event.
- Supporting tests: `tests/test_registry_application.py`, blob `5cac7d0588064c95cf08f2946f66660b91abe508`, covers cross-Business isolation, access revocation audit and Owner/non-Owner constraints; it is not a per-resource audit fault matrix.
- Boundary: only the Group Owner-write append-failure atomicity case is explicitly named in this focused test. No equivalent fault/lost-ack/restart test was identified here for Company, Business, LegalEntity, Department, Employee, Role or ReportingRelationship. Assignment remains deferred and PrincipalIdentity remains EC-01; neither is promoted by observed dynamic callers.

### FND-055 — Shared GovernanceService helper, four exact callers

- Source: `src/group_foundation/governance.py`, blob `74f530364dffee027d72f3225966814066502d2e`; four callers/actions remain exactly `decision.create`, `decision.transition`, `policy.create`, `policy.transition` under D05-W1-FND055-001.
- Focused tests: `tests/test_decision_policy_governance.py`, blob `15af600211dd375565113a0bb26732fd44a67a63`:
  - `test_decisions_policies_and_audit_metadata_survive_reopen` (line 180)
  - `test_failed_transaction_rolls_back_governance_and_audit` (line 258)
  - `test_nested_savepoint_rolls_back_audit_failure_but_outer_transaction_can_commit` (line 271)
  - `test_nested_success_remains_subject_to_outer_rollback` (line 310)
  - `test_nested_savepoint_supports_caller_owned_connection_transaction` (line 327)
  - `test_nested_failure_isolated_inside_caller_owned_connection_transaction` (line 343)
  - `test_nested_savepoint_isolates_all_four_governance_audit_callers` (line 387)
  - role separation and scope/lifecycle tests include `test_preparer_cannot_review_or_approve_own_decision` (line 46), `test_reviewer_identity_cannot_be_spoofed_by_caller_parameter` (line 72), `test_invalid_transition_and_missing_scope_are_rejected` (line 153), and `test_policy_owner_control_and_lifecycle` (line 166).
- Boundary: nested savepoint behavior and rollback isolation are now explicitly covered for all four callers in the SQLite reference. The helper still uses caller-supplied actor strings at its lower boundary, fresh event IDs and transition rationale in the audit reason; trusted wrapper provenance, stable source identity, correlation binding, D04 reason minimization, typed acknowledgement, exact-event recovery and production sink composition remain open. Invalid transitions/failed preconditions do not emit separate denial events.

### Cross-row caution

These test links improve evidence traceability only. They do not close D02 conformance or convert any FND row to CONFORMANT. FND-052 remains an access-attempt record rather than history completeness; FND-054 remains one-resource fault evidence, not an eight-resource matrix; FND-055 is local SQLite savepoint evidence, not a production durability or independent-witness guarantee.

**Execution boundary:** current-main source/test mapping and documentation only. No runtime or test code changed; no application tests were run; no policy disposition expanded.


## 21. EC-06 resource-family scope, parent binding and fault-test coverage (12 December 2026)

**Current-main baseline:** `298d551de3e6c2eb998dfac44131bd2e618e6170`.
- Owner facade source: `src/group_foundation/application.py`, blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`.
- SYSTEM producer source: `src/group_foundation/registry_service.py`, blob `f18607ac2a0b011de6d149deced1ea7492acd92a`.
- Focused atomicity test: `tests/test_registry_owner_write_atomicity.py`, blob `9fd5dc9fbcfed1447cbd4dd07759ff736ba17393`.

### Eight D05-approved resource types — observed Owner wrapper scope expressions

| Resource | Owner wrapper / event suffix | Owner event scope expression | Source observation |
|---|---|---|---|
| Group | `create_group_as_owner` / `group` | `group:{group_id}` | `application.py:1063–1067` |
| Company | `create_company_as_owner` / `company` | `group:{group_id}` | `application.py:1069–1073` |
| Business | `create_business_as_owner` / `business` | `business:{business_id}` | `application.py:1075–1079` |
| LegalEntity | `create_legal_entity_as_owner` / `legal_entity` | `company:{company_id}` | `application.py:1103–1110` |
| Department | `create_department_as_owner` / `department` | `organization:central` | `application.py:1112–1116` |
| Employee | `create_employee_as_owner` / `employee` | `employee:{employee_id}` | `application.py:1118–1122` |
| Role | `create_role_as_owner` / `role` | `department:{department_id}` or `organization:central` | `application.py:1124–1129` |
| ReportingRelationship | `create_reporting_relationship_as_owner` / `reporting_relationship` | `group:{group_id}` | `application.py:1146–1153` |

The shared Owner helper requires the trusted Owner context, opens the repository transaction, calls the ordinary RegistryService creator, then appends a separate employee-attributed `registry.owner_write.{resource_type}` event before returning (`application.py:1040–1061`). The RegistryService creator emits a distinct `registry.create.{resource_type}` event with actor `SYSTEM` inside its own repository transaction. The two actor/event meanings must remain separate.

### Composite Company + Business wrapper

`create_company_and_business_as_owner` creates both records in one outer repository transaction and appends two Owner events, one for Company and one for Business (`application.py:1081–1101`). The underlying creator calls also emit their respective SYSTEM create events. This is a four-event structural write sequence within the reference repository transaction; no dedicated named append-failure/lost-ack test for each of the four append positions was identified in the focused test reviewed.

### Test evidence and explicit limits

- `test_failed_owner_audit_rolls_back_registry_record_and_system_event` (`tests/test_registry_owner_write_atomicity.py:47`) explicitly tests a Group Owner-event append failure and rollback of the Group record plus its SYSTEM create event.
- `tests/test_registry_application.py` (`5cac7d0588064c95cf08f2946f66660b91abe508`) covers Business isolation, access revocation audit and Owner constraints, but the focused tests do not establish an eight-resource append-failure/lost-ack/restart matrix.
- `tests/test_request_boundary.py` has a negative trusted-context Owner wrapper check for Group creation; this is an authorization-boundary test, not a resource-family audit transaction matrix.
- The current-main source exposes additional wrappers for `assignment` and `principal_identity`; D05 scope remains unchanged: Assignment deferred, PrincipalIdentity EC-01. Observed code does not expand EC-06.

**Disposition:** source and scope map improved; atomicity evidence remains partial. No EC-06 row is promoted to CONFORMANT. The exact parent/scope binding and all-resource fault/ack matrix remain W1 blockers, along with D02/D04/Architecture-Security and AD-040 conditions.

## 22. EC-05 evidence registration, metadata access and integrity — current-main source/test trace

**Current-main baseline:** `298d551de3e6c2eb998dfac44131bd2e618e6170`.
- Service source: `src/group_foundation/evidence.py`, blob `7e6378694d65ee288cbf1e8949860f31e508e572`.
- Trusted facade source: `src/group_foundation/application.py`, blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`.
- Evidence reference tests: `tests/test_evidence_registry.py`, blob `ba6f51d21944b524ce28a322f1b9e25a9fe62b21`.
- Trusted identity/facade tests: `tests/test_trusted_identity.py`, blob `fa6aec99bd32ac13fe3404ef3eb898ce00219fa9`.

### Registration path

1. `FoundationApplication.register_evidence_as` derives a trusted employee ID and calls `EvidenceRegistryService.register` (`application.py:591–604)).
2. Service validates required fields, uploader registration, supported/existing target resource, duplicate evidence ID and content constraints (`evidence.py:183–201)).
3. It derives the resource-reference key, digest and metadata, then publishes bytes through `content_store.put_scoped` before opening the SQLite metadata/audit transaction (`evidence.py:203–216)).
4. Inside the repository transaction it adds EvidenceRecord and appends `evidence.register` with actor=employee, resource=evidence ID, scope=resource-reference key, outcome=`stored_unverified` (`evidence.py:228–236)).
5. If metadata/audit work raises, it attempts content deletion. If compensation fails, the original registration exception is preserved with cleanup failure as its cause; a scoped orphan may remain for read-only discovery (`evidence.py:237–248)).

The trusted registration facade does **not** invoke `require_scope` or another exact Group/Company/Business permission check. This is explicitly characterized by `test_register_evidence_as_currently_does_not_require_exact_scope_permission` in `tests/test_trusted_identity.py:268`. That test documents current behavior; it is not an accepted policy or authorization grant. Do not add an inferred permission or runtime check before the required D02/D05 and Architecture/Security disposition.

### Registration and content-store tests

`tests/test_evidence_registry.py` names the following relevant tests:
- `test_register_compensates_content_object_on_base_exception` (line 82).
- `test_failed_compensation_preserves_primary_error_and_reports_scoped_orphan` (line 111).
- `test_register_audit_append_failure_rolls_back_metadata_and_compensates_content` (line 156).
- `test_register_records_digest_and_starts_unverified` (line 202).
- `test_filesystem_content_and_sqlite_metadata_survive_full_restart` (line 333).
- `test_receipt_mismatch_cleanup_failure_preserves_primary_error_and_reports_orphan` (line 458).
- `test_register_append_then_error_rolls_back_metadata_audit_and_content` (line 555).

These prove selected SQLite/reference-store compensation, append-failure, append-then-error rollback, digest metadata and restart behavior. They do not prove distributed atomicity between an arbitrary production object store and SQLite, a durable typed receipt, exact operation identity/read-back after process restart, or recovery from ambiguous object-store put acknowledgement.

### Metadata access and integrity verification

- `FoundationApplication.get_evidence_as` and `verify_evidence_integrity_as` allow the uploader or enrolled Owner, audit missing/denied/allowed access, and append an allowed access event before returning metadata or invoking the verifier (`application.py:619–665`). This is an uploader-or-Owner rule, not proof of exact organizational-scope permission.
- `test_metadata_read_is_audited_without_exposing_content` (trusted identity tests line 734), `test_missing_evidence_lookup_is_audited_as_denied` (747), `test_non_uploader_evidence_metadata_and_integrity_access_are_denied_and_audited` (769), and `test_integrity_verification_access_and_result_are_both_audited` (756) characterize these paths.
- `test_integrity_access_audit_failure_prevents_verifier_invocation` (line 1019) proves that an allowed-access audit failure prevents verifier invocation; `test_verifier_failure_occurs_after_allowed_access_audit` (1050) proves the allowed access event can precede a later verification failure.
- Service-level `test_integrity_status_and_audit_roll_back_together_on_sqlite_append_failure` (line 492) and `test_integrity_append_then_error_rolls_back_status_and_audit` (line 596) cover SQLite reference rollback, including append-then-error.
- The read-only `check_integrity` path does not mutate metadata or audit history (`test_read_only_integrity_check_does_not_mutate_evidence_or_audit`, line 430; tamper variant line 443). It is distinct from the audited state-mutating `verify_integrity` path.

### Open W1 conditions

Exact-scope authorization and negative cross-scope tests; separate authorization action definitions for register/metadata/content/integrity/history; object-store put acknowledgement ambiguity; process interruption and compensation-failure discovery; production object-store/SQLite composition; typed D02 append outcome, stable source identity and exact-event read-back; post-read append/result binding; complete snapshot-pinned audit history; D04 minimization; Architecture/Security review and AD-040 independent assurance.

**Disposition:** evidence/test trace expanded only. No authorization policy inferred, no permission added, no runtime changes, no CONFORMANT status, no production or external operation authorized.


## 23. Injected audit-port write ordering, acknowledgement and recovery — current-main revalidation (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. The source blob SHAs below were re-fetched from this baseline. This section extends §16; it does not merge the 11-port population into FND-001–FND-077.

### 23.1 Cross-port result

| Port | Source blob SHA | Source write / audit order observed | Transaction relationship | Acknowledgement and recovery |
|---|---|---|---|---|
| WorkloadExchangeAuditSink | `0a5120bf9f726c5257b26eb48a3d0546d1c41aab` | Bootstrap verification → replay marker consume → registration lookup → issuer side effect → `issued` audit → bearer return. Broad exception also attempts `denied` after a post-issue audit failure. | Replay consume is its own adapter transaction; issuer and audit are not joined to it. | Port returns `None`; no stable issuance intent, issuer receipt/status lookup or restart reconciliation. Post-issue failure is OUTCOME UNKNOWN, not proof of denial. |
| TaskCreationAuditSink | `2d652033d4912df49e74ef11fde19a5a1aaccc5f` | Task create → execution-contract attach → audit call → return. | Task and contract repositories are required to share caller UoW; audit sink connection is not verified. | Protocol returns `None`; no typed receipt, exact-event read-back or sink recovery contract. |
| TaskTransitionAuditSink | `9dc9acd6febd6756287374d23ed0a5564cf0b6d2` | Policy transition → optional capacity release → task save → audit call → return. | Task/contract and exposed assignee-verifier connections are checked; injected audit sink is not connection-verified. | Protocol returns `None`; a sink error can occur after capacity/task side effects within the service UoW, but sink participation is unproven. |
| TaskOutputAuditSink | `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7` | Replay audit follows replay detection; new output save precedes `output.submit`; review queue audit follows result assembly; review save precedes accepted/rejected audit. | Task, contract and output repositories share the service transaction; audit sink connection is not verified. | Protocol returns `None`; local rollback tests with fake sinks do not prove durable sink receipt, cross-store atomicity or lost-ack recovery. Only five D05 actions are included. |
| HandoffAuditSink | `b1860c57960071768e44302a75c53e3751382bb0` | Handoff create/save precedes audit; transition save precedes audit. | Task/contract/handoff repositories share the service UoW; audit sink connection is not verified. | Protocol returns `None`; no typed receipt or sink read-back/recovery. D05 EC-07 inclusion remains absent. |
| OperationsReadAuditSink | `649ada575315dbc04788b035af626cb7d03544d3` | Read/list/report result is assembled before audit call; returned data follows audit call. | Query repositories use transaction context; audit sink connection is not verified. | Protocol returns `None`; audit failure can prevent result return after the read work; no durable read receipt or recovery contract. Not included in EC-07. |
| EvaluationRunAuditSink | `25151f43578f9f6078c297d8c17547d5caec88f0` | Replay audit before return; start audit before case execution; run record create before completion audit. | Run repository and audit sink are independent injected dependencies; no shared UoW is declared. | Protocol returns `None`; no exact scope in observed call, no typed receipt/read-back/reconciliation. Not included in EC-07. |
| TalentProfileAuditSink | `826d8015e238a22014f975dfd3c834bb3babfc3` | Create/update/read/version-read repository operation precedes audit call. | Service transaction wraps repository and audit calls; audit sink connection is not verified. | Protocol returns `None`; no stable source identity/read-back/recovery. UNCLASSIFIED; D05/D04 decision required. |
| AgentCapabilityProfileAuditSink | `9855622383a8646723cc5b56a3fe67db87760f4c` | Create/update/read operation precedes audit call after employee/principal binding validation. | Service transaction wraps repository and audit calls; audit sink connection is not verified. | Protocol returns `None`; no stable source identity/read-back/recovery. UNCLASSIFIED; distinct from human talent profiles. |
| TalentMatchAuditSink | `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4` | Ineligible result audit precedes rejection; failed reservation audit follows failed reserve; successful audit follows capacity reservation. | No explicit transaction joins capacity reservation and audit in the inspected verifier. | Protocol returns `None`; successful reservation followed by audit failure leaves reservation/audit state uncertain. UNCLASSIFIED. |
| AgentCapabilityMatchAuditSink | `e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d` | Ineligible result audit precedes rejection; failed concurrency-reservation audit follows failed reserve; successful audit follows reservation. | No explicit transaction joins reservation and audit in the inspected verifier. | Protocol returns `None`; successful reservation followed by audit failure leaves slot/audit state uncertain. UNCLASSIFIED. |

### 23.2 Source-specific observations and test boundary

**Workload Exchange.** The interface carries only `outcome`, optional `internal_subject` and `reason_code`; no request ID, correlation ID, exact organizational scope, issuer receipt or typed acknowledgement. Existing focused tests cover successful exchange, replay rejection, audience/registration/lifetime checks and key lifecycle, but not issuer-commit/lost-response, post-issue audit failure, stable-intent idempotency, same-intent concurrency or restart reconciliation. The current broad exception can mislabel a possibly issued credential as denied. The deep review at `docs/architecture/W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md` (current-main blob `7933880e6e988df682c3f7283352d999f3904814`) remains a conceptual review, not an approved runtime contract.

**Task Creation and Task Transition.** Both ports receive trusted principal and employee identifiers, typed task scope and correlation. The source service verifies selected repository connection relationships, but does not prove that the injected audit sink shares the same connection or authoritative store. Task Transition additionally calls capacity release before saving the task and appending the event for terminal transitions. Their D05 disposition remains NOT INCLUDED in EC-07.

**Task Output.** The only included action values remain exactly `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, and `output.review.rejected`. Submission/review writes precede their audit call; queue audit follows candidate/result assembly. Existing `tests/test_task_output_application_service.py` and `tests/test_d01_integrated_task_cycle.py` are reference/fake-sink evidence, not production sink composition or typed acknowledgement. No sixth action is inferred.

**Handoff and Operations Read.** Handoff creation/transition writes precede audit within the service transaction; Operations Read assembles the requested result before its audit call. In both cases repository connection checks do not bind the audit sink. Handoff/Operations remain NOT INCLUDED in EC-07. A failed read audit can prevent a result being returned even though the read work was already performed; this is not equivalent to a failed read or a durable denial record.

**Evaluation Run.** `evaluation.started` is appended before case execution; `evaluation.completed` follows run-record creation; `evaluation.replay` precedes returning an existing run. The repository and sink are independent dependencies, so a completion-audit failure can follow a persisted run. The observed calls do not carry an exact Group/Company/Business Scope. D05 inclusion remains absent.

**Talent and agent capability profiles.** Human profile actions are `profile_created`, `profile_updated`, `profile_read`, and `profile_version_read`; agent capability profile actions are `agent_capability_profile_created`, `agent_capability_profile_updated`, and `agent_capability_profile_read`. Both include actor principal/employee, target employee, Group ID, version and purpose. Repository and audit calls are inside a service transaction, but the sink connection is not verified. The four action families remain UNCLASSIFIED; purpose/minimization and source-of-record review are required. Human talent and agent capability records must not be merged.

**Talent and agent matching.** Both matching verifiers audit ineligible outcomes before raising, and audit failed reservation after the reservation attempt. On the eligible path, capacity/slot reservation occurs before the success audit call, without an explicit transaction joining the two. Therefore audit failure after a successful reservation is a side-effect ambiguity, not proof the reservation was rolled back. The human port includes competency/gap and effort/capacity fields; the agent port includes missing capability/tool-version and concurrency fields. Both remain UNCLASSIFIED and require separate D05 classification, D04 minimization and D01/D02 failure semantics.

### 23.3 Shared acknowledgement/recovery conclusion

All 11 inspected Protocol surfaces expose no typed COMMITTED / REJECTED / UNKNOWN receipt. A service-level transaction context is not evidence that the injected sink participates in the same transaction. No exact-event read-back, history completeness receipt, durable sink identity or restart recovery protocol was established by this revalidation. Constructor searches in the bounded 10-Dec review found test compositions only; this means **NO NON-TEST COMPOSITION IDENTIFIED BY THAT SEARCH / PRODUCTION WIRING UNKNOWN**, not proof that production wiring is globally absent.

The 11 ports remain separate from the 77 direct Foundation constructor rows and from Group Tool witness and TIA source outboxes. No new D05 action, event class, permission, bridge, adapter or producer migration is inferred. The only existing inclusion remains the five exact Task Output actions. Workload Exchange remains deferred candidate EC-01; Task Creation, Task Transition, Handoff, Operations Read and Evaluation Run remain outside EC-07; four workforce/talent ports remain unclassified.

**Execution boundary:** source and documentation revalidation only. No runtime/test changes and no application tests were run. No row or port is declared CONFORMANT.


## 24. FND-036–050 identity/session rows — exact test-name and assertion mapping (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section maps existing test source and test names to the D05 rows; it does not convert test-family coverage into row conformance. Source row values and D05 classifications remain unchanged.

### 24.1 Human authentication and workload authentication

| D05 row | Producer meaning | Exact test evidence | What the tests establish / do not establish |
|---|---|---|---|
| FND-036 | Human credential verification failure; SYSTEM / identity scope / denied | `tests/test_request_boundary.py` — `test_missing_credential_is_audited_with_request_correlation` (309), `test_malformed_provider_claims_are_audited_as_authentication_failure` (322); `tests/test_session_administration_atomicity.py` — `test_authentication_failure_audit_commits_before_rejection_returns` (69); `tests/test_trusted_identity.py` — `test_authentication_success_and_failure_are_audited_without_credentials` (669). | Proves missing/malformed/verification failure paths append a generic failure event and session-administration test confirms failure audit commit before rejection. Request-boundary tests at 342/365 show append rejection can replace the known denial/authentication error. It does not prove a typed receipt, witness or identity-scope completeness. |
| FND-037 | Human verified principal rejected because workforce identity is inactive/missing; employee scope | `tests/test_trusted_identity.py` — `test_inactive_workforce_identity_is_denied_after_authentication` (295); `test_authentication_success_and_failure_are_audited_without_credentials` (669). | Proves post-verification workforce eligibility denial and separate failure/success audit presence. The inspected assertions do not fully enumerate every FND-037 event field or provide durable read-back. |
| FND-038 | Human successful authentication/session creation; employee actor/scope | `tests/test_trusted_identity.py` — `test_authentication_success_and_failure_are_audited_without_credentials` (669), `test_failed_success_audit_rolls_back_new_sqlite_session` (882), `test_success_audit_append_then_error_rolls_back_new_sqlite_session` (937). | Proves success event presence without credential leakage and SQLite reference transaction rollback when success audit rejects or appends then raises, including reopen assertions. It does not prove production adapter behavior or D02 typed acknowledgement. |
| FND-039 | Workload credential verification/replay failure; SYSTEM / identity:workload | `src/group_foundation/application.py:186` is the producer. Search located workload authorizer integration documentation and TIA authorizer tests, but no direct test asserting this exact Foundation event/action/resource/scope/outcome in the inspected test set. | **DIRECT ROW ASSERTION NOT MAPPED.** Do not treat human authentication failure tests or ToolBroker denial tests as proof of this distinct Foundation producer. |
| FND-040 | Verified workload principal rejected as not an Active registered virtual agent; employee scope | Producer: `src/group_foundation/application.py:207`. No exact test assertion for `identity.workload.authentication.denied` was identified in the bounded test search. | **DIRECT ROW ASSERTION NOT MAPPED.** TIA authorizer tests exercise an abstraction/mock boundary and do not by themselves prove this Foundation event. |
| FND-041 | Workload principal lacks active role + exact scope assignment; Business scope | Producer: `src/group_foundation/application.py:231`. No exact test assertion for `identity.workload.assignment.denied` was identified in the bounded test search. | **DIRECT ROW ASSERTION NOT MAPPED.** The authorization path's existence is not evidence that this denial event is persisted and read back. |
| FND-042 | Workload successful authentication/session; employee actor/scope | Producer: `src/group_foundation/application.py:250`. No exact test assertion for `identity.workload.authentication.success` was identified in the bounded test search. | **DIRECT ROW ASSERTION NOT MAPPED.** Do not substitute human session success (FND-038) or TIA authorizer mock tests. |

### 24.2 Session lifecycle and external identity binding

| D05 row | Producer meaning | Exact test evidence | What the tests establish / do not establish |
|---|---|---|---|
| FND-043 | Revoke newly issued session after immediate trusted-context validation failure | `tests/test_request_boundary.py` — `test_immediate_context_validation_failure_revokes_new_session` (285); `test_revoked_session_cannot_reenter_protected_request_boundary` (397). | Proves session revocation and request-boundary behavior. The separate revocation event is emitted before the request-boundary denial; failure of the revocation transaction prevents the later denial append. No typed receipt/history completeness proof. |
| FND-044 | Self-revocation/logout | `tests/test_trusted_identity.py` — `test_session_revocation_invalidates_current_context` (404); `test_session_revocation_persists_after_sqlite_reopen` (411); `tests/test_session_administration_atomicity.py` — `test_self_logout_audit_failure_rolls_back_session` (223). | Proves invalidation, SQLite reopen persistence and rollback on audit failure. The exact source event's complete field tuple and production adapter remain unproven. |
| FND-045 | Owner administrative revocation of one session | `tests/test_trusted_identity.py` — `test_owner_can_revoke_another_session_but_non_owner_cannot` (439); `tests/test_session_administration_atomicity.py` — `test_admin_revoke_audit_failure_rolls_back_session` (178), `test_admin_revoke_baseexception_rolls_back_session_and_audit` (196). | Proves Owner/non-Owner boundary and selected rollback behavior. No typed D02 receipt or independent witness. |
| FND-046 | Owner session inventory read; FOUNDATION_ONLY | `tests/test_trusted_identity.py` — `test_owner_can_list_and_bulk_revoke_employee_sessions` (639), `test_non_owner_cannot_list_or_bulk_revoke_sessions` (658); `tests/test_session_administration_atomicity.py` — `test_session_inventory_audit_commits_before_return_and_survives_reopen` (101), `test_session_inventory_audit_failure_rolls_back_and_leaves_connection_idle` (127). | Proves redacted inventory access boundary, audit-before-return and SQLite reopen/rollback. `test_audit_history_result_has_no_snapshot_or_completeness_receipt` (298) is an explicit limit for history completeness, not a reason to promote this read-only row to witness-required. |
| FND-047 | Owner bulk employee-session revocation | `tests/test_trusted_identity.py` — `test_owner_can_list_and_bulk_revoke_employee_sessions` (639), `test_non_owner_cannot_list_or_bulk_revoke_sessions` (658); `tests/test_session_administration_atomicity.py` — `test_bulk_revoke_failure_rolls_back_all_sessions_and_audit` (151). | Proves Owner boundary, bulk effect and selected all-or-nothing SQLite rollback. No production adapter or typed receipt. |
| FND-048 | Owner binds external identity to existing Active workforce identity | `tests/test_trusted_identity.py` — `test_external_subject_and_internal_identity_uniqueness` (179), `test_sqlite_external_binding_survives_repository_reopen` (317), `test_authenticated_context_is_required_and_actor_is_derived` (254). | Proves uniqueness, binding persistence after SQLite reopen and trusted actor derivation at nearby facade boundaries. No dedicated append-failure/append-then-error assertion for this exact `external_identity.bind` event was identified. |
| FND-049 | External identity deactivation revokes sessions; reactivation does not revive them | `tests/test_trusted_identity.py` — `test_external_identity_deactivation_revokes_sessions_and_reactivation_does_not_restore` (469), `test_binding_deactivation_rolls_back_if_session_revocation_fails` (503). | Proves session invalidation and rollback when revocation fails. Exact action `identity_session.revoke_external_identity` is part of the path; full event-field/read-back and independent sink evidence are not established. |
| FND-050 | External identity binding active/inactive state change | `tests/test_trusted_identity.py` — `test_external_binding_rejects_malformed_identifiers_and_active_state` (82), `test_external_identity_deactivation_revokes_sessions_and_reactivation_does_not_restore` (469), `test_binding_deactivation_rolls_back_if_session_revocation_fails` (503), `test_owner_cannot_deactivate_own_only_external_identity_binding` (592). | Proves input/state validation, Owner guard, session consequences and selected rollback. The test family does not directly assert every `external_identity.state` event field or typed acknowledgement. |

### 24.3 Cross-row transaction and failure semantics

- `tests/test_session_administration_atomicity.py` blob `afcec34651e1d947a65867594f7407a3e17f0c31` covers selected SQLite reference transaction behavior for failure audit, inventory, bulk revoke, admin revoke and self logout.
- `tests/test_trusted_identity.py` blob `fa6aec99bd32ac13fe3404ef3eb898ce00219fa9` covers external binding/session lifecycle and human authentication success-audit rollback/append-then-error.
- `tests/test_request_boundary.py` blob `772629dd87de4ca748a4ee85f941dd110154cfe0` distinguishes missing-credential and verifier-failure event behavior from post-authentication session revocation and request-boundary denial.
- The observed failure semantics are not uniform: authentication failure append rejection may replace the primary authentication error; session mutation + audit paths are rolled back together by the SQLite reference adapter; external-binding deactivation includes session revocation in the transaction; request-boundary denial follows successful boundary-validation revocation. Do not normalize these semantics without D02/D01/D04 and Architecture/Security decisions.
- No dedicated Foundation workload-authentication test proving FND-039–042 exact persisted rows was located in the bounded search. TIA authorizer mock tests and current source inspection are not substitutes.

### 24.4 Related row cross-references and remaining mapping

- FND-051, FND-056 and FND-057 remain EC-05 resource-reference evidence rows. Their registration, metadata-access and integrity tests are mapped in §22; they are excluded from this organizational-scope witness schedule with reason, not exempt from native evidence controls.
- FND-052–055 are mapped in §20 (Owner audit history, session lifecycle, Owner registry writes and GovernanceService).
- FND-058–059 (SoD policy) still require exact test-file/assertion mapping; source disposition remains FOUNDATION_ONLY for draft and WITNESS_REQUIRED for approval. Do not infer test coverage from the D05 decision memo.
- FND-060 remains the dynamic RegistryService producer; §21 maps the eight EC-06 resource wrappers and the Group-only fault witness, but does not close all resource-specific failure positions.
- FND-061 ToolBroker and FND-062 TIAApplication remain subject to their exact actor/effect/action dispositions in §12–§16 and the D05 decision records. FND-062's two dynamic operational-analysis actions remain UNKNOWN / NOT_PROVABLE.
- FND-063–065 provider reconciliation/usage/model usage require separate source-outbox-to-relay acknowledgement mapping. Existing model-usage test family is strong on SQLite outbox/relay retries and lost acknowledgements, but does not automatically prove the two reconciliation source families or production scheduling.
- FND-066–077 retain the row-level tests and gaps already recorded in §14; FND-076 and FND-077 still lack direct assertions for their respective Foundation event fields.

**Disposition:** test-name mapping expanded for FND-036–050. FND-039–042 and FND-058–059 remain direct-test mapping gaps. No D05 disposition, permission, producer wiring, runtime code, or conformance status changed. No application tests were run.


## 25. FND-058–059 SoD and FND-063–065 EC-09 — exact test and relay mapping (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. Source blob SHAs below are current-main values. This section closes the previous NOT MAPPED test-name index for FND-058–059 and FND-063–065; it does not upgrade any row to CONFORMANT or alter D05 disposition.

### 25.1 FND-058 — SoD policy draft

- **D05 row:** `src/group_foundation/sod_policy_registry.py:141`; action `foundation.sod_policy.create_draft`; resource `foundation_sod_policy`; Group scope `group:{policy.group_id}`; outcome `draft`; FOUNDATION_ONLY.
- **Source blob:** `f060886ad868a4b08a355a0d12f81fb5ef4e158b`.
- **Direct test:** `tests/test_foundation_sod_policy_registry.py` blob `2992ec0bf295cabcbe2f2b66b8cb84711418db05`:
  - `test_draft_requires_exact_foundation_owner_approval_before_activation` (line 72) proves draft state and that draft cannot be returned as latest approved.
  - `test_newer_draft_blocks_fallback_to_older_approved_policy` (line 110) proves latest-version semantics prevent fallback to older approved policy.
  - `test_duplicate_policy_version_is_rejected` (line 125) proves duplicate version rejection.
  - `test_policy_and_foundation_must_share_connection_for_approval` (line 134) tests the shared-connection guard on approval; the draft path has the corresponding source guard.
- **SQLite integration/fault tests:** `tests/test_foundation_sod_sqlite_integration.py` blob `ac22e4cca0cd6db154bb55f8d4a65723df542465`:
  - `test_real_sqlite_owner_approval_policy_and_candidate_adapter_integrate_read_only` (155) establishes integrated read-only candidate verification after policy setup.
  - `test_sod_policy_draft_append_then_error_rolls_back_insert_and_audit_after_reopen` (185) exercises append-then-error and confirms policy row/audit absent after reopen.
- **Limit:** these are reference SQLite and integrated application tests. They do not establish independent witness delivery, typed D02 append receipt, exact-event history completeness or production composition.

### 25.2 FND-059 — SoD policy approval

- **D05 row:** `src/group_foundation/sod_policy_registry.py:210`; action `foundation.sod_policy.approve`; resource `foundation_sod_policy`; Group scope `group:{current.policy.group_id}`; outcome `approved`; WITNESS_REQUIRED.
- **Source blob:** `f060886ad868a4b08a355a0d12f81fb5ef4e158b`.
- **Direct tests:** `tests/test_foundation_sod_policy_registry.py`:
  - `test_draft_requires_exact_foundation_owner_approval_before_activation` (72) verifies the policy cannot become active until exact Foundation Owner approval is verified and then checks the approval action in the audit event.
  - `test_unapproved_or_stale_foundation_request_cannot_activate_policy` (93) verifies stale/non-approved Foundation request state leaves the policy in draft.
  - `test_newer_draft_blocks_fallback_to_older_approved_policy` (110) verifies latest version is authoritative.
- **SQLite integration/fault tests:** `tests/test_foundation_sod_sqlite_integration.py`:
  - `test_real_sqlite_owner_approval_policy_and_candidate_adapter_integrate_read_only` (155) integrates Owner-approved policy and candidate adapter.
  - `test_sod_policy_approval_append_then_error_rolls_back_status_and_audit_after_reopen` (226) exercises audit append-then-error, status rollback and post-reopen persistence.
- **Limit:** FND-059's D05 WITNESS_REQUIRED classification is not satisfied merely by these tests. They exercise Foundation audit append in the same SQLite transaction; they do not prove a separate independent witness/anchor, production witness adapter, or cross-domain acceptance. The test fixture's integrity verifier is a supplied callable in the unit suite; the integration test uses the Foundation evidence verifier. Preserve that distinction.

### 25.3 FND-063 — provider reconciliation terminal outbox

- **D05 row:** `src/tia/agents/reconciliation_outbox.py:53`; action mapping `tia.provider_reconciliation.{entry['action'].lower()}`; resource `tia_provider_reconciliation`; Business scope derived from `business_id`; outcome from source row. D05: WITNESS_REQUIRED for `settle_confirmed_result` and `owner_approved_usage_overrun`; FOUNDATION_ONLY for `release_confirmed_not_executed`; UNKNOWN otherwise.
- **Source blob:** `7220b6e62d7280fcc42f24f9e54b898191a4f30a`.
- **Source transaction:** `SQLiteTIAReconciliationStore` coordinates invocation, usage reservation, reconciliation case and terminal audit-outbox insertion through one caller-managed SQLite connection. The terminal outbox event is part of the coordinated resolution transaction. The relay constructs deterministic Foundation event ID `tia-reconciliation-outbox:{event_id}`, preserves case/business/actor role/evidence digest and correlation, appends, and on ordinary append exception queries the exact resource and requires exactly one event equal to the intended immutable event before acknowledgement.
- **Exact tests:** `tests/test_tia_reconciliation_outbox.py` blob `55ed31e07651e939ffcea96afc352b57a297597d`:
  - `test_relay_appends_payload_free_event_and_acknowledges` (63).
  - `test_retry_after_anchor_append_before_ack_is_idempotent` (81).
  - `test_reconciliation_batch_propagates_cancellation_and_keeps_event_pending` (98).
  - `test_reconciliation_batch_isolates_failed_event_and_reports_oldest_pending` (114).
  - `test_cancellation_after_foundation_append_keeps_reconciliation_event_pending_for_retry` (222).
  - `test_reconciliation_append_committed_then_response_lost_is_confirmed_before_ack` (433).
  - `test_reconciliation_append_and_readback_unknown_outcome_stays_pending` (466).
  - `test_duplicate_same_id_foundation_readback_is_ambiguous_and_not_acknowledged` (506).
- **Limit:** these tests exercise the reference outbox/relay and test Foundation repository. They do not prove an independently durable production Foundation anchor, production scheduler/worker, witness delivery, or every terminal transition/overrun caller composition. The separate injected `ReconciliationAuditSink` Protocol calls for inspect/pre-decision/failure outcomes are not silently counted as these terminal outbox events.

### 25.4 FND-064 — provider usage reservation/settlement/release outbox

- **D05 row:** `src/tia/agents/reconciliation_outbox.py:142`; finite action map from provider usage outbox outcome; resource `tia_provider_usage`; Business scope `business:{business_id}`. D05: WITNESS_REQUIRED for `settled`; FOUNDATION_ONLY for `reservation_recorded` and `released_before_invocation`; UNKNOWN otherwise.
- **Source blob:** `7220b6e62d7280fcc42f24f9e54b898191a4f30a`; underlying source guard is `src/ai_group_platform/usage.py` (provider usage guard, separate from model usage).
- **Source transaction:** provider usage reservation/settlement/release state and its payload-free audit outbox row are committed in the same source SQLite transaction. Relay requires reservation, Group/Company/Business, actor, task/correlation, provider/service/tool, idempotency and payload digest, provider request/receipt reference, actual units/cost/currency and outcome. It maps only the three exact approved outcomes, appends deterministic Foundation event ID `tia-provider-usage-outbox:{event_id}`, confirms exact event after ordinary append error, then acknowledges source row.
- **Exact tests:** `tests/test_tia_reconciliation_outbox.py`:
  - `test_provider_usage_batch_isolates_failed_event_and_retries_without_duplicate` (156).
  - `test_settlement_and_usage_audit_outbox_are_atomic_and_relayable` (239).
  - `test_foundation_append_failure_keeps_settled_usage_event_pending` (304).
  - `test_pre_invocation_release_relays_distinct_lifecycle_audit_events` (360).
  - `test_provider_usage_outbox_health_is_payload_free_and_counts_pending_age` (385).
  - `test_invalid_settlement_audit_event_rolls_back_usage_settlement` (392).
  - `test_conflicting_existing_event_is_not_acknowledged` (419).
  - `tests/test_platform_usage.py` blob `2cfaf0d0efd92c6766de362304174870cf428f44`: `test_usage_audit_outbox_acknowledgement_owns_and_commits_transaction` (307), `test_usage_audit_outbox_acknowledgement_rejects_caller_transaction` (328), `test_usage_audit_outbox_acknowledgement_rolls_back_on_update_failure` (351).
- **Limit:** test relay and SQLite guard evidence is not a provider's independent attestation, payment authorization, live paid-use approval or proof of production relay scheduling. Provider receipt authenticity and exact provider trust profile remain separately gated.

### 25.5 FND-065 — model usage lifecycle outbox

- **D05 row:** `src/tia/agents/model_usage_audit.py:220`; action `tia.model_usage.{item.event_type}`; resource `tia_model_usage`; Business scope from the model usage item's exact scope; outcome from lifecycle status. D05: WITNESS_REQUIRED for `invocation_counted` and `invocation_outcome_uncertain`; FOUNDATION_ONLY for `reservation_created` and `released_before_invocation`; UNKNOWN otherwise.
- **Source:** model usage state/event/outbox is separate from provider usage and provider reconciliation. `SQLiteModelUsageGuard` writes lifecycle state and payload-free outbox in the same transaction. `SQLiteModelUsageAuditOutboxRelay` resolves source role/worker to a Foundation actor, persists the mapping, appends deterministic Foundation event, and acknowledges only after exact append/confirmation.
- **Tests:** `tests/test_tia_model_usage_audit.py` blob `5e8ef9561812fa1637deec1a050f3f242758eb14`:
  - `test_reservation_and_payload_free_outbox_are_committed_together` (66), `test_outbox_insert_failure_rolls_back_reservation_and_lifecycle_event` (90).
  - `test_worker_bound_outbox_uses_exact_worker_actor_resolver` (102), `test_actor_identity_must_resolve_for_exact_role_and_business_scope` (505).
  - `test_foundation_append_then_transport_error_is_confirmed_without_duplicate` (133), `test_foundation_unavailable_leaves_outbox_pending` (146), `test_incomplete_foundation_read_does_not_acknowledge_existing_event` (153), `test_ambiguous_duplicate_foundation_read_is_not_acknowledged` (204), `test_conflicting_existing_foundation_event_id_is_not_acknowledged` (256).
  - `test_ack_failure_replays_by_confirming_existing_foundation_event` (290), `test_sqlite_foundation_append_is_committed_before_outbox_ack` (320), `test_sqlite_foundation_commit_cancellation_rolls_back_and_keeps_source_pending` (337), `test_outbox_and_foundation_delivery_survive_database_restart` (385).
  - `test_sqlite_foundation_commit_then_lost_response_is_confirmed_before_ack` (520), `test_foundation_read_exception_fails_closed_before_append` (625), `test_commit_then_lost_response_and_verification_read_failure_stays_pending_until_retry` (661), `test_source_ack_commit_then_lost_response_is_confirmed_on_retry` (728), `test_source_ack_commit_failure_rolls_back_and_retry_confirms_foundation_event` (794), `test_relay_batch_isolates_failures_and_retries_only_pending_rows` (860).
  - `tests/test_tia_model_usage_governance.py` blob `5a78fd546b66c6b36c72e360dd0dbd11199bb3cf`: worker/task-attempt identity persistence (62), Business scope/quota (88), unknown outcome semantics (103), exact pre-invocation release identity (115), duplicate attempt rejection (129), cross-scope/provider/model rejection (143), database reopen (163), concurrent quota reservation (192).
  - `tests/test_tia_postgres_model_usage_audit.py` blob `3c7eb3e8229fa8b51baa046aacd51f57ce52e3ce`: append-then-transport-error confirmation (104), Foundation unavailable leaves source pending (114), lost source acknowledgement re-confirms without duplicate (122), conflict/ambiguity never acknowledged (153), worker identity (172).
- **Limit:** model-usage relay has the strongest inspected lost-ack/restart and actor-resolution test set among these three families, including a Postgres relay test module. This still does not identify a production resolver/scheduler or prove independent witness durability, production backup/restore, or Architecture/Security acceptance.

### 25.6 Cross-family distinctions and acceptance boundary

1. FND-063 reconciliation terminal rows, FND-064 provider usage rows and FND-065 model usage rows are three distinct source evidence streams. Do not merge their source IDs, actor semantics, scope, state machines or delivery receipts.
2. Reconciliation and provider-usage relay share `ReconciliationOutboxRelay` but use separate source-store interfaces, resource types, event IDs, action mapping and acknowledgement methods. Model usage uses a separate relay and explicit role/worker actor resolver.
3. The inspected relays append then acknowledge; after ordinary append exception they use exact event-ID/content read-back. Conflicting, duplicate-ambiguous or incomplete reads remain unacknowledged. Batch methods isolate ordinary per-row exceptions; cancellation semantics are separately tested in the reconciliation/provider relay and model-usage paths.
4. Source outbox atomicity and relay retry tests are not equivalent to independent witness inclusion. D05 WITNESS_REQUIRED rows remain blocked on applicable D02/D04/D01 and Architecture/Security requirements, including stable actor binding, exact action/outcome, witness receipt and independent failure-domain evidence.
5. Production relay scheduling/composition was not established by these bounded source/test inspections. Do not infer it from test runtime factories, PostgreSQL adapter tests or an operations contract.
6. No provider credential, paid provider use, spend, contract, settlement authorization, production activation, new action, permission, witness bridge or retention rule is approved by this mapping.

**Disposition:** FND-058–059 and FND-063–065 now have exact test-name/line mapping. This closes the prior inventory's test-index NOT MAPPED label only. It does not close their conformance dimensions or W1 cross-domain contract. No application tests were run in this documentation pass.


## 26. FND-066–077 catalog, venture binding and Company Factory — exact test mapping (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section replaces the §12 test-index NOT MAPPED label for the bounded FND-066–077 families with exact test names and source limits. It does not change D05 classification. Test evidence for a domain event/repository is not automatically an assertion of the separate Foundation AuditEvent mirror.

### 26.1 Catalog approval — FND-066–069

Source: `src/group_operating_systems/catalog/approval_application.py`, blob `3c44bb503c2c163e1302cc582ec2cc42545e6cdc`; tests: `tests/test_catalog_approval_application.py`, blob `b7846c15457cd6cf453554efca388c8b8c97ae88`.

- **FND-066 — `catalog.approval.case.created`, FOUNDATION_ONLY:** `test_case_and_event_are_persisted_and_reloaded` (line 59) proves the catalog case and its own `created` domain event persist/reload. It does not directly assert the separate Foundation AuditEvent action/actor/scope tuple emitted by the application facade.
- **FND-067 — `catalog.approval.case.read`, EXCLUDED_WITH_REASON:** the suite has no named direct Foundation audit assertion for the read event. The D05 exclusion is read-only access, not a claim that the action was witnessed.
- **FND-068 — `catalog.approval.events.read`, EXCLUDED_WITH_REASON:** same distinction; repository domain-event retrieval is not proof of a Foundation read-event assertion. No witness gate is required by D05.
- **FND-069 — `catalog.approval.{event}`, MIXED:** `test_transition_uses_optimistic_version_and_appends_version_event` (69) proves versioned catalog domain events for `submitted`; `test_case_transition_and_event_roll_back_together` (93) proves transition/domain-event rollback. These are catalog repository events, not a direct assertion of each Foundation mirror action. The bounded D05 set remains WITNESS_REQUIRED for submitted/reviewed/CEO/director decisions, FOUNDATION_ONLY for withdrawn, UNKNOWN for other dynamic values. The unit test shown does not enumerate every D05 action or independently prove its Foundation mirror.
- **Transaction boundary:** catalog repository owns its case/event writes under the caller connection; application tests also reject caller-owned transactions at constructor boundary (line 34). Do not infer the Foundation mirror append shares the catalog repository transaction solely from the domain-event repository tests.
- **D05 boundary:** D05-W1-EC03-002 keeps catalog case/event stream distinct from Foundation AuditEvent. This section preserves that distinction.

### 26.2 Venture task binding — FND-070–073

Source: `src/group_operating_systems/strategy/venture_task_binding_application.py`, blob `daa45f3b67f0599a87b8a233b657829741c13f34`; tests: `tests/test_venture_task_binding_application.py`, blob `0a17d0edf7a874f90a412fe2050c6ce8f82234e9`.

- **FND-070 — `venture.task_binding.proposed`, FOUNDATION_ONLY:** `test_create_persists_exact_proposal_and_foundation_audit` (225) directly covers proposal persistence and Foundation audit; `test_create_fails_without_explicit_foundation_grant` (234), `test_create_requires_resolved_preparer_identity` (240) cover authorization/actor prerequisites.
- **FND-071 — `venture.task_binding.reviewed`, FOUNDATION_ONLY:** `test_review_requires_resolved_independent_reviewer_and_persists` (252), `test_wrong_reviewer_is_denied` (267), `test_dependent_binding_requires_predecessor_review` (275) cover reviewer separation and ordering. `test_audit_failure_rolls_back_proposal_and_review_writes` (296) covers audit failure rollback for proposal/review writes.
- **FND-072 — `venture.task_binding.read`, EXCLUDED_WITH_REASON:** `test_list_for_plan_requires_read_permission_and_is_audited` (335) proves the list/read access path is permission-gated and audited; no witness gate is required by D05.
- **FND-073 — `venture.task_binding.list`, EXCLUDED_WITH_REASON:** same read/list test (335) is the direct access-control reference; its assertions must not be promoted to a witness requirement.
- Additional boundary evidence: `test_constructor_rejects_caller_owned_transaction_without_committing_it` (177), `test_repositories_must_share_foundation_transaction_connection` (347), `test_only_one_review_can_be_recorded_per_binding` (323). These test transaction ownership, shared repository connection and one-review constraint; they do not provide typed D02 receipt, exact event read-back or production sink proof.

### 26.3 Company Factory provisioning — FND-074

D05: WITNESS_REQUIRED. The exact provisioning source and its fault/retry evidence are already mapped in §14 and D05 row-level disposition `D05-W1-FND074-001`. Relevant current-main test family: `tests/test_strategy_company_provisioning.py`, blob `9f8daaa4ee4caeacc846773b4ad8a600064e38ff`, including `test_audit_append_rejection_rolls_back_company_business_and_provisioning` (499), `test_audit_append_then_error_rolls_back_all_provisioning_writes` (529), `test_successful_commit_with_lost_ack_retries_after_blueprint_supersession` (803), and `test_committed_retry_survives_fresh_file_backed_composition` (943). These remain SQLite reference evidence, not independent witness or production adapter acceptance. Do not duplicate or expand the §14 source claims here.

### 26.4 Company Factory workforce fit — FND-075

- **D05 row:** `src/group_operating_systems/workforce/company_factory_fit_service.py:189`; action `company_factory.workforce_fit.assess`; resource `company_workforce_fit_assessment`; Business scope; outcome `result.status.value`; FOUNDATION_ONLY.
- **Source blob:** `109f110944a35aa6dec5ec5f3374ba97f592edcf`.
- **Integration tests:** `tests/test_company_factory_d09_full_e2e.py`, blob `ad44fb3427864c448fa44860cd7e9c8c679ed5b0`: `test_full_company_factory_to_d09_ai_agent_fit_keeps_principal_and_evaluation_evidence_separate` (261) and `test_full_company_factory_to_d09_fit_assessment_persists_exact_source_and_policy_chain` (375). They prove fit result, source/policy evidence chain, persistence and no workforce side effects. They do not directly assert the exact Foundation AuditEvent emitted at line 189.
- No dedicated test directly asserting action, actor, resource, Business scope and status for the Foundation fit-assessment audit event was identified in this bounded search.

### 26.5 Company Factory Owner-decision preparation — FND-076

- **D05 row:** `src/group_operating_systems/strategy/company_factory_owner_decision.py:272`; action `company_factory.owner_decision.create`; resource `company_factory_owner_decision`; Business scope; outcome `draft`; FOUNDATION_ONLY.
- **Source blob:** `e253ce9152e27d1343473a765b38955c29b98120`.
- **Tests:** `tests/test_strategy_company_factory_owner_decision.py`, blob `cda56da82331d8571fb51372de2cc27d60b90197`: `test_exact_preflight_requires_independent_review_and_owner_decision` (166), `test_superseded_readiness_blocks_submission` (202), `test_requester_and_preparer_must_be_distinct` (218), `test_non_owner_cannot_make_final_decision` (226).
- **Important distinction:** the test at line 166 checks the related Foundation `approval_request` audit outcomes `draft/submitted/reviewed/approved`; it does not directly assert the separate `company_factory.owner_decision.create` Foundation event emitted by the service. No exact Foundation event assertion for FND-076 was identified in this bounded test file.
- D05-W1-EC03-002 classifies this as Owner-decision preparation evidence, not final decision, provisioning, activation or commitment.

### 26.6 Company Factory workforce preparation — FND-077

- **D05 row:** `src/group_operating_systems/strategy/company_factory_workforce_preparation.py:469`; action `company_factory.workforce_preparation.create`; resource `company_workforce_preparation`; Business scope; outcome `draft`; FOUNDATION_ONLY.
- **Source blob:** `961edcb34d86a9f4e70af660e32d993d37c3ab32`.
- **Tests:** `tests/test_strategy_company_factory_workforce_preparation.py`, blob `a8427c913b980a78b18ce29eb0f576e906f306a2`: `test_requires_final_owner_approval_before_preparation` (71), `test_d09_preparation_maps_roles_without_workforce_side_effects` (80), `test_preparation_round_trip_preserves_new_demand_and_reads_legacy_records` (123), `test_only_group_scoped_d09_hr_assignment_can_prepare` (156), `test_d09_assignment_without_owner_approved_permission_is_denied` (164), `test_superseded_readiness_blocks_preparation` (173), `test_duplicate_preparation_is_rejected_without_second_audit_write` (187).
- The duplicate test verifies no second audit write by count; it does not assert the first exact Foundation event's complete action/actor/resource/scope/outcome tuple. The preparation tests establish DRAFT artifact and no workforce assignment/identity/permission/tool activation side effects, not staffing commitment.
- No dedicated append-rejection/append-then-error rollback or exact-event read-back test for this producer was identified in this bounded test file.

### 26.7 Consolidated gaps

1. FND-066/069 catalog tests directly cover the catalog's own domain-event stream; exact Foundation mirror assertion remains unproven in the named test file. Preserve the EC-03 stream separation.
2. FND-070/071 venture binding has direct Foundation audit test coverage and selected audit rollback; typed D02 acknowledgement/read-back and production sink acceptance remain open.
3. FND-072/073 read/list rows remain EXCLUDED_WITH_REASON per D05; access-control audit tests do not create a witness requirement.
4. FND-074 has the strongest Company Factory transaction/retry fault coverage in this family, but WITNESS_REQUIRED and independent assurance remain open.
5. FND-075 and FND-076 lack direct exact-event assertions in the inspected test files. FND-077 has a duplicate-write count assertion but not a complete exact-event assertion or append-failure matrix.
6. Catalog, venture, Owner-decision, workforce-preparation and Company Factory provisioning records/events remain distinct sources. Do not merge catalog domain events, Owner approval request/ApprovalRecord, Owner-decision preparation, workforce preparation, fit assessment or provisioning into one generic "approval" event.

**Disposition:** exact test names mapped for FND-066–077. Direct Foundation event assertion gaps remain explicitly visible for FND-066/069, FND-075/076/077 as described. No D05 classification, permission, producer wiring or conformance status changed. No application tests were run.


## 27. FND-061 ToolBroker and FND-062 TIAApplication — exact test/action mapping (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section adds bounded exact test mapping and preserves the policy and source boundaries. It does not mark either producer conformant.

### 27.1 FND-061 — ToolBroker Foundation audit sink

- **Source:** `src/tia/agents/audit_sink.py`, blob `e9c66bb7acf0f890dd1426b55e566ae38d01b50e`; `src/tia/agents/tool_broker.py`, blob `3cf8f1d422fc27115fd5a6146c36df7f95be40b6`.
- **Exact Foundation event:** action `tia.tool.invoke`, resource `tia_tool_invocation`, resource ID = task ID, Business/Company/Group scope selected from the typed task Scope, outcome = source-native ToolBroker outcome. Sink uses random `tia-audit:{uuid4()}` event ID and appends through injected `RegistryRepository.append_audit` (None return); reason contains task/tool/idempotency/payload digest/approval and optional attempt metadata, not raw payload.
- **D05 disposition:** `D05-W1-FND061-001`, source decision blob `b371b257d54c69f3ddf56cb1abe32140f4a68bce`:
  - policy-bound READ_ONLY: FOUNDATION_ONLY;
  - policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT: WITNESS_REQUIRED;
  - role-only execution with role ID as event actor: UNKNOWN / NOT_PROVABLE for every effect class.
  This is mixed disposition; do not generalize policy-bound test evidence to role-only execution.

**Exact tests:**
- `tests/test_tia_foundation_authorizer.py`, blob `e4d3116e7c23fd15a1cd2bc9fe02ad23940124c1`:
  - `test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor` (447) is the strongest integrated worker→Foundation authentication→ToolBroker→Foundation sink test. It verifies the persisted event action/resource/task/correlation/Business scope, started/completed outcomes, authenticated employee actor and attempt reference; the adapter separately receives the role ID; raw payload/secret sentinel is absent.
  - It uses the in-memory Foundation repository and a shared SQLite task/invocation ledger fixture. It is an integrated reference test, not proof of an independently durable production sink.
- `tests/test_tia_tool_broker.py`, blob `5c0033d38fe0b97f816d31d4f67fc8e71f6aef8d`:
  - `test_policy_bound_tool_audit_uses_worker_and_attempt_identity` (228) checks the audit port receives employee worker ID and attempt ID.
  - `test_internal_write_records_start_and_completion` (673), `test_external_side_effect_requires_owner_approval_and_audit` (682), `test_external_side_effect_is_denied_without_approval_verifier` (700), `test_rejected_approval_blocks_external_adapter` (710), `test_adapter_timeout_is_recorded_as_unknown_side_effect_outcome` (720) cover effect/outcome sequencing in the fake audit port.
  - `test_already_unknown_transition_does_not_repeat_reconciliation_or_terminal_audit` (730), `test_unknown_transition_failure_prevents_reconciliation_hook_and_terminal_audit` (784), `test_final_audit_failure_after_tool_execution_requires_reconciliation` (831) cover post-entry ambiguity and failure sequencing.
  - `test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay` (915), `test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract` (942) show that both lost-ack and apparent rejection retain the claim because sink has no typed receipt.
  - `test_mark_unknown_requires_exact_single_transition_and_confirms_same_unknown_row` (990), `test_mark_unknown_missing_exact_invocation_fails_closed` (1012), `test_mark_unknown_conflicting_terminal_state_fails_closed` (1027), `test_mark_unknown_lost_commit_ack_reads_back_exact_unknown_record` (1041), `test_concurrent_duplicate_claims_have_exactly_one_winner` (1075) cover invocation-ledger state, not Foundation append receipt.
  - `test_unbound_tool_audit_preserves_role_id_as_role_reference` (1108) directly characterizes the role-only actor value; it does not convert role ID into an accepted human/non-human actor identity.
  - `test_post_entry_reconciliation_hook_receives_raw_exception_object_characterization` (1288) is explicitly characterization, not approval of passing arbitrary exception objects to future adapters.
- `tests/test_tia_runtime_composition.py`, blob `c808f7cd5694b677c14beef4b529eebd5bd99592`:
  - `test_worker_and_tool_broker_share_required_foundation_authorizer` (34) verifies authorizer instance wiring only; its fixture does not execute a tool or prove a persisted ToolBroker event.

**Gaps / limits:**
1. The integrated persisted-event test proves only policy-bound READ_ONLY path with in-memory Foundation repository. The WITNESS_REQUIRED INTERNAL_WRITE/EXTERNAL_SIDE_EFFECT branches are represented by fake audit-sink tests; no independent witness receipt/anchor is proved here.
2. Role-only execution remains supported by source, but `role_id` actor remains UNKNOWN / NOT_PROVABLE under D05. The role-only characterization test is not acceptance.
3. Sink has random event ID per call, no typed COMMITTED/REJECTED/UNKNOWN result, no exact Foundation event-ID lookup/read-back, and no durable sink identity/restart recovery protocol. Invocation ledger state/read-back does not prove Foundation append state.
4. ToolBroker effect-class ceiling and destination-fencing admission checks are conditional on `execution_policy`. The current concrete Discovery Candidate INTERNAL_WRITE adapter independently rejects unbound calls, but generic broker alone does not establish that all future injected effectful adapters fail closed.
5. Runtime composition tests establish explicit caller-supplied dependency wiring; no production ToolRegistry, credential provider, worker lifecycle or production sink composition is established.
6. D01/D02/D04 conditions, Architecture/Security review and AD-040 remain open. No external side effect, provider call, spend, outreach, witness bridge or production activation is authorized.

### 27.2 FND-062 — TIAApplication shared audit helper and operational-analysis actions

- **Source:** `src/tia/application.py`, blob `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5`; shared helper at line 106; operational assessment caller at line 601.
- **Helper semantics:** random `tia-audit:{uuid4().hex}` event ID; authenticated Foundation employee ID actor; fixed `outcome="completed"`; `scope_key=business:{business_id}`; no reason, source correlation or source occurrence timestamp supplied by helper; direct `Foundation.repository.append_audit` returns no typed receipt.
- **D05 disposition:** `D05-W1-FND062-001`, blob `29a5a6c22d2276554474daac3108d81a62bec638`, adds only five exact actions to the original 17, making 22 exact helper action values FOUNDATION_ONLY. Any unlisted helper value remains UNKNOWN / NOT_PROVABLE. The two dynamic operational-analysis values below are not in either exact action list.
- **Exact API test:** `tests/test_api_tia_requests.py`, blob `4ee00eab40354f0b5d93f5432ace81222656318f`:
  - `test_operational_assessment_api_is_authenticated_persisted_and_included_in_report` (251) checks CSRF denial, successful assessment, persistence/version, reuse, wrong-Business denial and report inclusion.
  - At lines 309–311 it asserts that the Foundation repository's action set contains both `tia.operational_analysis.run` and `tia.operational_analysis.reuse`.
  - The test does not assert the full event tuple (event ID, actor, resource type/ID, Business scope, outcome), append failure/append-then-error rollback, lost-ack read-back, or which exact invocation caused each action.
- **Current disposition:** both `tia.operational_analysis.run` and `tia.operational_analysis.reuse` are UNKNOWN / NOT_PROVABLE for D05 exact-action policy coverage because they are not among the 22 exact actions in D05-W1-EC08-001 + D05-W1-FND062-001. A test asserting an action exists does not create D05 approval. Do not infer approval from permission `tia.analysis.run`; permission and emitted audit action are different fields and policy schedules.
- **Transaction/source ordering:** `run_operational_assessment_as` authorizes `tia.analysis.run`, opens Foundation repository transaction, runs assessment, then emits one of the two dynamic helper actions and returns the result after transaction. The API test proves happy-path run and reuse, not append failure rollback or transaction-owner/connection behavior.
- **Required next disposition:** preserve both exact dynamic values as UNKNOWN / NOT_PROVABLE pending an explicit D05 exact-action decision and D02/D04/Architecture-Security review. Do not rename them, silently map them to `tia.analysis.run`, or add them to the approved set through inventory work.

### 27.3 Consolidated FND-061/FND-062 gap statement

1. FND-061 has an integrated persisted-event test for policy-bound READ_ONLY only; WITNESS_REQUIRED effects, role-only actor attribution, typed Foundation acknowledgement/read-back, independent witness and production composition remain open.
2. FND-062's existing API test checks both operational-analysis action strings are present but the two exact actions remain outside the 22-value D05 approved set. Their policy disposition is UNKNOWN / NOT_PROVABLE, not FOUNDATION_ONLY.
3. The FND-061 and FND-062 source event IDs are random-per-call. Neither source helper/sink provides a stable semantic-transition ID or typed append receipt in the inspected interface.
4. This mapping is evidence indexing only. No action/permission, actor schema, sink contract, witness bridge, provider, runtime behavior, deployment or production authority is changed. No application tests were run.


## 28. FND-060 EC-06 registry creation — resource-by-resource source and fault-test matrix (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. D05 decision `D05-W1-EC06-001` is a bounded policy-class approval only. The eight included resources are Group, Company, Business, LegalEntity, Department, Employee, Role and ReportingRelationship. `assignment` remains deferred; `principal_identity` remains EC-01. Ten observed source values must not be confused with eight approved EC-06 values.

### 28.1 Shared source contract

- `src/group_foundation/registry_service.py`, blob `f18607ac2a0b011de6d149deced1ea7492acd92a`, `_record_registry_creation` line 17 creates deterministic event ID `registry:create:{resource_type}:{resource_id}`, actor `SYSTEM`, action `registry.create.{resource_type}`, resource type/ID, scope key, outcome `created`. It calls `append_audit` within each registration method's repository transaction.
- `src/group_foundation/application.py` Owner wrapper, blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`: `_create_registry_record_as_owner` wraps registry registration and a second Owner-attributed event in one outer transaction. The system creation event and Owner event are distinct records and must not be merged.
- Owner event uses random `registry:owner-write:{resource_type}:{resource_id}:{uuid4()}`, enrolled Owner employee ID, action `registry.owner_write.{resource_type}`, same resource identity/scope, outcome `created`.
- Direct registry source uses SYSTEM actor; do not infer a human initiator. Owner wrappers require authenticated enrolled Owner before opening the write transaction.
- The source interface's append return is not a typed COMMITTED/REJECTED/UNKNOWN receipt. Deterministic system event ID does not by itself provide an adapter-independent exact read-back or complete-history proof.

### 28.2 Eight approved EC-06 resource rows

| Resource / exact actions | Source scope and parent checks | Exact inspected test evidence | Fault/ack disposition |
|---|---|---|---|
| Group — `registry.create.group`, `registry.owner_write.group` | `group:{group_id}`; nonblank ID/name | `tests/test_registry_owner_write_atomicity.py` blob `9fd5dc9fbcfed1447cbd4dd07759ff736ba17393`, `test_failed_owner_audit_rolls_back_registry_record_and_system_event` (48) | Direct Owner-event failure rolls back Group row plus system event and Owner event. Only resource with this exact Owner-wrapper fault test. |
| Company — `registry.create.company`, `registry.owner_write.company` | `group:{group_id}`; nonblank ID/name; referenced Group exists | `tests/test_phase1_acceptance_scenario.py` blob `8ae842fea5d379e07fd2f6565899a8d39715394d` (broad baseline; see below) and `tests/test_postgres_foundation_workforce_repository.py` (creation/read-port setup only) | No dedicated Company Owner-event append rejection/append-then-error/lost-ack test identified. |
| Business — `registry.create.business`, `registry.owner_write.business` | `business:{business_id}`; referenced Company exists and Company.group_id equals Business.group_id | Same phase-one acceptance scenario checks Group/Company/Business actions and reopen for Business A | No dedicated Business Owner-event fault/lost-ack matrix identified. |
| LegalEntity — `registry.create.legal_entity`, `registry.owner_write.legal_entity` | `company:{company_id}`; Company exists; registered name, jurisdiction and evidence reference required | `tests/test_foundation.py` blob `8ef7bca190c7d3dea5e8fad59538d6fc70d52901`, `test_legal_entity_requires_evidence_reference` (66) covers validation only; PostgreSQL workforce repository setup creates a legal entity | No dedicated successful exact Foundation event assertion or Owner-event fault/lost-ack test identified. |
| Department — `registry.create.department`, `registry.owner_write.department` | `organization:central`; nonblank ID/name | `tests/test_phase1_acceptance_scenario.py` seeds approved central organization and asserts department count 9; this is aggregate setup, not an exact per-record event tuple assertion | No dedicated Department Owner-event fault/lost-ack test identified. |
| Employee — `registry.create.employee`, `registry.owner_write.employee` | `employee:{employee_id}`; nonblank ID/name | Phase-one scenario asserts aggregate employee count; `tests/test_registry_owner_write_atomicity.py` uses an Owner employee fixture but does not exercise employee creation as Owner | No dedicated Employee Owner-event fault/lost-ack test identified. |
| Role — `registry.create.role`, `registry.owner_write.role` | `department:{department_id}` when set, else `organization:central`; referenced Department must exist when supplied | Phase-one scenario seeds roles and tests authorization consequences, not exact Role event tuple | No dedicated Role Owner-event fault/lost-ack test identified. |
| ReportingRelationship — `registry.create.reporting_relationship`, `registry.owner_write.reporting_relationship` | `group:{group_id}`; Manager and Report employees and Group exist; manager != report; database uniqueness and foreign keys | `tests/test_reporting_relationship_schema_migrations.py` blob `48238ae4f7a310134f30e6f67fa0a9f8a3db96ac`, `test_reporting_relationship_record_and_audit_rollback_together` (189) | Direct system-event append failure rolls back record and event. Owner wrapper's separate Owner-event failure is not tested for this resource. |

**Source-derived validation distinctions:** Company validates Group existence; Business validates Company existence and exact Group match; LegalEntity validates Company and non-empty registration evidence reference; Department has central-organization scope; Employee has employee self-scope; Role validates optional Department; ReportingRelationship validates both employees and Group plus no self-reporting. The tests above do not provide equal per-resource coverage of these conditions or event fields.

### 28.3 Supporting tests and their exact limits

- `tests/test_phase1_acceptance_scenario.py` current-main blob must be treated as the exact fetched blob; it exercises a SQLite acceptance scenario, asserts `registry.create.group/company/business` actions exist, and after database reopen confirms a Business creation event for `BUS-A`. It does not enumerate complete actor/resource/scope/outcome tuples for all eight resources or fault-inject their Owner wrappers.
- `tests/test_registry_application.py` blob `5cac7d0588064c95cf08f2946f66660b91abe508` tests Business isolation/access, not EC-06 creation event conformance.
- `tests/test_reporting_relationship_schema_migrations.py` also tests reporting schema constraints/migration fail-closed behavior (lines 58–178); those are schema/record integrity tests, not the complete EC-06 audit producer matrix.
- `tests/test_postgres_foundation_workforce_repository.py` contains a RegistryService read-port integration test and creates representative registry records. It does not constitute the full eight-resource append-fault matrix or production audit-anchor acceptance.

### 28.4 Outstanding FND-060 fault and acceptance matrix

1. Add exact event assertions per approved resource: action, SYSTEM actor, resource type/ID, scope key, outcome and deterministic source event ID; separately assert Owner employee actor and Owner action where Owner wrappers are invoked.
2. Fault-inject both append rejection and append-then-error for the system event and Owner event for all eight approved resources.
3. Cover nested `create_company_and_business_as_owner` failures at each of its two system appends and two Owner appends; verify neither record nor any of four events partially commits.
4. Verify lost commit acknowledgement and retry against exact stable event identity without duplicate or false absence; preserve UNKNOWN where exact resolution is unavailable.
5. Test every parent/scope validation and prove scope/resource binding across SQLite and PostgreSQL adapters; do not infer PostgreSQL parity from SQLite-only tests.
6. Distinguish non-Owner/internal RegistryService call paths and their SYSTEM actor provenance from Owner wrappers. No higher-level human initiator is established by SYSTEM.
7. Keep assignment and principal_identity out of EC-06 acceptance; their policy classes remain deferred/EC-01 respectively.
8. Typed D02 acknowledgement/read-back, D01 operational handling, D04 minimization/provenance, Architecture/Security and AD-040 independent assurance remain prerequisites.

**Disposition:** FND-060 now has a resource-by-resource bounded evidence matrix, but only Group Owner-wrapper failure and ReportingRelationship system-event failure have exact dedicated append-failure rollback tests identified. The other six resource types do not have equivalent dedicated fault coverage in this inspection. No row marked CONFORMANT and no runtime/test change made.


## 29. Integrated W1 evidence closure ledger — current bounded disposition (12 December 2026)

**Purpose:** consolidate the evidence-index progress in §§12–28 into one operational closure ledger. This section is a navigation and gate-control aid; it does not replace the exact D05 source rows, producer-specific evidence, Architecture/Security decisions or required independent assurance.

### 29.1 Evidence-index coverage

| Evidence family | Inventory location | Current bounded result | Remaining closure condition |
|---|---|---|---|
| Direct Foundation AuditEvent population (77 D05 rows) | §§4, 12–15 and producer-family sections below | Source rows remain distinct; exact policy dispositions are preserved. Test/source mapping has been refined for the families explicitly listed below. | Complete row-by-row source, actor, scope, transaction, sink, receipt, read-back/recovery and exact-head test evidence for every applicable row. Do not infer that a family-level section closes an unmentioned row. |
| EC-02 scoped access and authorization | §§17–18 | FND-028/FND-029 and permission-governance evidence are mapped with explicit denial-preservation and rollback limits. Dynamic/caller-supplied permission values remain unproven. | D02 complete denial and allowed-path semantics; stable identity, exact scope, append-fault/read-back/restart/concurrency evidence; D01 operational channel decision. |
| EC-01 identity, authentication and sessions | §§19, 24; cross-reference §22 for FND-051/056/057 | FND-032–035 and FND-036–050 have bounded source/test mapping. FND-039–042 still lack direct persisted-row assertions in the bounded test search. | Complete workload principal/employee/worker/assignment actor binding, pre-service denial enumeration, append rejection/lost-ack/recovery, and exact event tuple evidence. Keep permission revocation in EC-02. |
| EC-05 evidence records and metadata | §22 | Content-first registration, metadata/audit transaction, compensating delete and selected integrity tests are mapped. | Exact-scope authorization, object-store/SQLite atomicity and ambiguous-delete recovery, typed receipt/read-back, minimization and production composition. |
| EC-06 registry resources | §§21, 28 | Eight approved resource types are mapped; assignment remains deferred and principal_identity remains EC-01. Dedicated append-failure rollback coverage is uneven and Group/ReportingRelationship-specific. | Eight-resource exact tuple and fault matrix; four-event Company+Business rollback; lost-ack/stable identity; parent/scope parity across SQLite/PostgreSQL. |
| EC-07 and injected/alternate ports | §§16, 23 | Eleven ports are kept separate from the 77 direct constructors. Only the five existing Task Output actions are included in EC-07; other dispositions are unchanged. | Per-port source identity, actor/scope, transaction ownership, typed receipt, read-back/recovery and production composition; Workload Exchange issue-before-audit risk remains open. |
| EC-03 / EC-04 governance and approval families | §§18, 20, 25–26 | Approval, DecisionRecord, catalog domain events, SoD policy, venture binding, Company Factory preparation and provisioning are kept as distinct records/streams. | Exact Foundation mirror assertions where missing; role separation and exact package/version/scope; D02 receipt/recovery and applicable witness evidence. |
| EC-09 reconciliation and usage streams | §25 | FND-063, FND-064 and FND-065 have separate outbox/relay and test mappings, including bounded retry/read-back behavior. | Production relay scheduling/composition and independent witness durability; preserve each stream's event identity, actor and state machine. |
| TIA-specific producers | §27 | FND-061 ToolBroker and FND-062 TIAApplication source/action/test evidence is mapped. Two dynamic operational-analysis actions remain UNKNOWN / NOT_PROVABLE. | Typed append receipt, stable source identity, exact Foundation read-back, production sink composition; role-only ToolBroker actor remains unresolved; do not expand D05 actions or permissions by inference. |
| Catalog, Venture and Company Factory | §26 | FND-066–077 test mapping is refined; FND-066/069, FND-075/076/077 have the exact Foundation-event assertion gaps stated in §26. Read/list exclusions remain unchanged. | Direct event tuple and fault tests where absent; retain catalog-domain-event / Foundation-mirror and preparation / decision / provisioning distinctions. |

### 29.2 Cross-cutting closure gates

The following gates remain cumulative. A local test or one producer's successful reference transaction cannot waive another gate.

1. **D02 — NOT CROSS-DOMAIN ACCEPTED.** The eight semantic questions and adapter/contract gaps in §15 remain open. In particular: begin ambiguity and exact-identity absence proof; caller-owned transaction/staged receipt resolution; persisted staged-receipt recovery after adapter restart; conflict preservation; transaction-owner/UoW binding; and exact producer/port coverage.
2. **D01 — operational handling remains conditional.** Incident and notification creation/dispatch authority is not inferred from a recommendation or from low-level persistence. UNKNOWN, conflict and incomplete history must remain unresolved/fail-closed under the approved operational procedure.
3. **D04 — records/provenance/minimization remain conditional.** Proposals are not accepted policy. No generic retention, legal-hold, deletion, export, historical-read or severity/retry/RTO/RPO rule is inferred.
4. **D05 — exact finite action/resource/outcome sets remain controlling.** No wildcard, dynamic action expansion, permission rename or action equivalence is inferred. UNKNOWN / NOT_PROVABLE remains a hold.
5. **Architecture/Security review and AD-040 independent assurance remain outstanding.** Reference SQLite/in-memory/PostgreSQL tests are bounded engineering evidence, not independent witness custody or production assurance.
6. **Production composition is not established by test composition.** No test factory, dependency-injection fixture or source-level Protocol proves production sink, relay, credential-provider or worker lifecycle wiring.
7. **No row is declared CONFORMANT by this inventory.** A completed test index is not producer-to-sink acceptance.

### 29.3 Package-level disposition and prohibited inferences

- The inventory and reconciliation are evidence-index documents, not an implementation approval, producer migration authorization, W0/W1 acceptance or production-readiness declaration.
- No runtime/API/schema/permission/provider/credential/key/retention/export/deployment change is authorized by these sections.
- No paid provider use, spend, contract, settlement, external outreach, Telegram dispatch, witness bridge, cutover or production activation is authorized.
- W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
- No application tests were run for this documentation update.

**Next evidence work:** close the remaining exact-row and source/actor/scope/transaction mappings without changing semantics; then assemble the package-level acceptance matrix and a single batched test plan. Any gate requiring an Owner, Architecture/Security, D01/D02/D04/D05 or AD-040 decision stays explicitly blocked while independent evidence work continues.


## 30. FND-039–042 workload authentication — targeted source and test revalidation (12 December 2026)

**Evidence baseline:** current main 298d551de3e6c2eb998dfac44131bd2e618e6170. This section refines the earlier §24 statement that FND-039–042 lacked direct persisted-row assertions in the bounded test search. It does not change the EC-01/D05 disposition or claim conformance.

### 30.1 Exact source rows and current source locations

- **D05 source schedule:** docs/implementation/W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md, blob c66cfc08307fe747ab5e73073178adce2156b6b3, rows at lines 72–75. All four rows are EC-01 / WITNESS_REQUIRED.
- **Current producer source:** src/group_foundation/application.py, blob 222590f30a1e7f61f5344c4ec3842dd8cc656ad2. The source line locations have moved from the D05 schedule's historical locators; current action statements are at lines 222, 241, 265 and 284 respectively.

| Row | Current action / resource | Current actor / scope / outcome | Source behavior |
|---|---|---|---|
| FND-039 | identity.workload.authentication.failure / workload_credential | SYSTEM / identity:workload / denied | Credential verification or replay-protection AuthenticationError is caught; a fresh random event ID is appended through _append_audit_in_transaction, then the public result is AccessDeniedError. The event uses generic credential_attempt; it does not identify an unverified principal. |
| FND-040 | identity.workload.authentication.denied / workload_identity | SYSTEM / employee:{principal.employee_id} / denied | After verified claims resolve to a principal, inactive/missing/non-virtual employee or principal state is denied and audited. The resource ID is the resolved principal ID. |
| FND-041 | identity.workload.assignment.denied / workload_identity | principal.employee_id / business:{scope.business_id} / denied | A missing active assignment matching employee, requested role and exact Group/Company/Business scope is denied and audited. The source checks the enumerated active assignment statuses; the event's Business scope is derived from the requested Scope. |
| FND-042 | identity.workload.authentication.success / workload_identity | principal.employee_id / employee:{principal.employee_id} / authenticated | A bounded context must contain session ID, expiry and CSRF token. Foundation creates the session and appends the success event inside one repository.transaction(), then tracks the context. |

**Source-specific transaction boundary:** src/group_foundation/trusted_identity.py, blob 210ff17ac6f6ad1b32b09bd0565c390cd8dbbb47, implements the workload replay guard. The SQLite replay store owns an independent consume/commit boundary and requires an idle connection (lines 596–634); _BoundedWorkloadCredentialVerifier consumes the credential ID before returning verified claims (lines 648–692). The later session creation plus FND-042 success append share the Foundation repository transaction. Do not flatten replay consumption and session/audit creation into one assumed transaction. The separate transaction-participant contract, blob 357a1ddb1be5d1c2a04b9d49d4b3ed3729c0a1d2, records this distinction at lines 11–37.

### 30.2 Exact tests and what they do not prove

- tests/test_tia_foundation_authorizer.py, blob e4d3116e7c23fd15a1cd2bc9fe02ad23940124c1:
  - test_active_virtual_agent_receives_only_foundation_approved_capabilities (239) exercises a real Foundation application path and checks temporary session closure, but does not assert the FND-042 persisted event tuple.
  - test_policy_bound_task_requires_worker_specific_foundation_identity (247), test_human_identity_cannot_authenticate_as_virtual_agent (283), test_agent_must_have_the_exact_active_role_assignment (288), test_workload_credential_cannot_be_replayed (304), and the SQLite replay tests (328, 338, 359, 392, 415) cover identity/worker/role/replay behavior. They do not assert FND-039–042 event rows.
  - test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor (447) directly asserts the separate FND-061 tia.tool.invoke events (action/resource/actor/scope/outcome/attempt and payload minimization). It is not an assertion of the four EC-01 workload-authentication events.
- tests/test_trusted_identity.py, blob fa6aec99bd32ac13fe3404ef3eb898ce00219fa9:
  - test_authentication_success_and_failure_are_audited_without_credentials (669) asserts human authentication success/failure and credential minimization; it is not workload-authentication event coverage.
  - TrustedAuthenticationAtomicityTests.test_failed_success_audit_rolls_back_new_sqlite_session (line 884) and test_success_audit_append_then_error_rolls_back_new_sqlite_session (line 919) cover human authentication success/session atomicity, not FND-042 workload success.
- docs/implementation/W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md, blob 54e6c49f1da265f0882ad0147739a5cd0169d514, identifies that Foundation authorization failures can occur before ToolBroker's started event. It does not provide a persisted-row assertion for FND-039–042.

**Bounded negative finding:** in the inspected EC-01 decision, Foundation workload-authentication source, test_tia_foundation_authorizer.py, test_trusted_identity.py, and the pre-service denial map, no dedicated test was identified that asserts the complete persisted Foundation event tuple for each of FND-039, FND-040, FND-041 and FND-042, or injects rejection/append-then-error/lost acknowledgement for each of those four event appends. This is a bounded search finding, not a claim that no such test exists anywhere in the repository.

### 30.3 Remaining D02 evidence

1. Add direct exact-row assertions for all four outcomes, including event ID behavior, actor namespace, resource type/ID, exact scope, outcome, timestamp/correlation presence where supplied, and absence of credentials/token/CSRF/raw provider error material.
2. Fault-inject audit append rejection and append-then-error independently for FND-039, FND-040 and FND-041. Preserve the known authentication denial separately from audit-delivery failure; current _append_audit_in_transaction can propagate an append exception in place of the intended AccessDeniedError, and no source-specific test in the inspected suites characterizes that behavior.
3. Fault-inject FND-042 success append failure and append-then-error with a workload identity; prove session rollback and reopen behavior. The human-authentication analogue is not a substitute.
4. Characterize replay-marker commit followed by later principal/assignment denial: the replay marker is already consumed even though no workload session is created. Preserve this independent boundary in retry semantics; do not promise replayability or rollback without a separately reviewed design.
5. Resolve lost-ack behavior with stable source identity and exact read-back. The current four event IDs are random per call and the source append API does not return a typed receipt.
6. Keep FND-039–042 WITNESS_REQUIRED. D02 cross-domain acceptance, D01 operational handling, D04 minimization/provenance, Architecture/Security review and AD-040 independent assurance remain prerequisites.

**Disposition:** source behavior and relevant neighboring tests are now mapped more precisely; direct exact-event and workload-specific append-fault evidence remains NOT MAPPED / OPEN. No row is CONFORMANT. No runtime/test changes or application tests were performed.


## 31. D02 SQLite reference-adapter test inventory — current-main exact-head refresh (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section refreshes the test index for the already documented D02 R1–R8 docket; it does not accept the proposal or authorize a runtime correction.

### 31.1 Exact source and test heads

| Artifact | Current-main blob | Bounded role |
|---|---|---|
| `src/group_foundation/audit_contract.py` | `0576d4954340b96d5e15b2e4ba009988ff2a6a6d` | V1 immutable envelope, append receipt and exact-lookup value objects |
| `src/group_foundation/audit_adapters.py` | `0edd3b406f2d3957500d134bee7847644c6185cc` | In-memory and SQLite reference adapters |
| `tests/test_foundation_audit_contract.py` | `2c49cce87fbd9066d2122d0d6693436b6b861bee` | Value-object invariants |
| `tests/test_foundation_audit_adapters.py` | `f5352c1fc346fd90b974e9c9a292edd95b914718` | Adapter behavior, transactions, exact lookup, lost-ack and concurrency |
| `docs/implementation/W1_D02_SQLITE_FOUNDATION_AUDIT_REFERENCE_ADAPTER_CONFORMANCE_REVIEW_2026-12-10.md` | `e99ee9fc6d555c014a86a463e9a1925178edeb24` | Existing bounded technical review; its stated evidence baseline predates the current-main SHA above |

### 31.2 Positive tests actually present

The adapter suite contains the following named tests (line numbers are from the exact blob above):

- Identity and idempotency: `test_standalone_append_commits_and_exact_readback_matches` (101), `test_same_identity_same_content_is_idempotent` (110), `test_same_identity_different_content_is_rejected_without_overwrite` (120), `test_exact_absence_is_authoritative` (129).
- Caller-owned UoW: `test_caller_owned_transaction_returns_staged_until_commit` (141), `test_outer_rollback_resolves_staged_receipt_as_rejected` (157), `test_staged_resolution_waits_until_transaction_ends` (188), `test_staged_resolution_rejects_invalid_owner_outcome` (201), `test_staged_receipt_cannot_be_resolved_by_another_transaction_reference` (300).
- Ambiguity and recovery: `test_exact_readback_resolves_unknown_commit_acknowledgement` (170), `test_unknown_exact_readback_preserves_receipt_for_safe_retry` (210), `test_owner_commit_claim_without_exact_event_remains_unknown` (237), `test_rollback_claim_conflicting_with_visible_staged_event_remains_unknown` (310), `test_lost_outer_commit_ack_is_resolved_by_exact_readback` (407).
- Concurrency and persistence: `test_exact_absence_is_unknown_while_another_writer_is_uncommitted` (246), `test_event_survives_connection_reopen` (319), `test_concurrent_same_identity_appends_resolve_to_one_event` (336).
- Shared UoW composition: `test_outer_unit_of_work_resolves_staged_append_as_committed` (380), `test_outer_unit_of_work_rollback_resolves_staged_append_as_rejected` (394), `test_registry_and_foundation_append_commit_in_one_shared_uow` (444), `test_shared_uow_rollback_refreshes_registry_cache_and_rejects_audit` (462).

The contract suite separately checks source-namespaced identity, complete canonical immutable equality, schema-version validation, provenance ordering/uniqueness, staged receipt transaction reference requirements, resolved receipt shape, and preservation of the full stored envelope for `FOUND_CONFLICT`.

### 31.3 Remaining gaps confirmed by source/test comparison

1. **Begin failure / prior durable identity:** source returns `REJECTED` when standalone `BEGIN IMMEDIATE` raises; no named test establishes authoritative exact absence in that failure path when the same identity may already be durable. Existing exact-absence and lock tests cover different paths.
2. **Caller-UoW append exception:** an SQLite error in `_insert_or_compare` while a caller transaction is active returns `UNKNOWN` without the caller's `transaction_ref` and without registering the identity in `_staged_by_transaction`. No named test covers receipt recovery for this branch.
3. **Adapter restart after staged append:** `_staged_by_transaction` is process-local. `test_event_survives_connection_reopen` covers a standalone committed event, not resolution of a persisted STAGED receipt using a newly constructed adapter.
4. **Conflict propagation:** the contract lookup preserves `FOUND_CONFLICT`, but SQLite `resolve_staged` maps that result to append `REJECTED`. Existing `test_same_identity_different_content_is_rejected_without_overwrite` and contract-level conflict test do not assert conflict preservation through staged resolution.
5. **Transaction ownership:** tests reject missing/orphan/forged references and exercise intended shared-UoW wiring. The string `transaction_ref` is nevertheless not itself a cryptographic or object-capability proof of the transaction owner; composition remains a caller/UoW contract.
6. **Adapter-specific absence proof:** SQLite locking semantics are bounded to this local reference adapter. The shared enum alone does not prove complete absence for any future remote, replicated or partitioned adapter.

### 31.4 Disposition

The exact-head refresh confirms substantial positive reference-adapter tests and four specific unclosed implementation/test gaps (begin-failure absence, caller-UoW exception receipt, staged restart recovery, and staged conflict propagation), plus transaction-owner and adapter-specific completeness constraints. These are not silently converted into implementation authorization: D02 remains NOT CROSS-DOMAIN ACCEPTED; the reference adapter remains non-production; no producer migration is authorized. No row is CONFORMANT. No runtime/test change and no application test run occurred.


## 32. EC-06 RegistryService and Owner-write fault coverage — exact-head source/test revalidation (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section refines §21/§28 resource-level failure coverage against the exact current source and two directly inspected tests. It does not change the D05 resource boundary or classify any row as conformant.

### 32.1 Exact source heads and source behavior

| Artifact | Current-main blob | Observed role |
|---|---|---|
| `src/group_foundation/registry_service.py` | `f18607ac2a0b011de6d149deced1ea7492acd92a` | Ten `register_*` paths and SYSTEM `registry.create.{resource_type}` helper |
| `src/group_foundation/application.py` | `222590f30a1e7f61f5344c4ec3842dd8cc656ad2` | Owner context gate, shared Owner-write helper, ten wrapper families and nested Company+Business wrapper |
| `tests/test_registry_owner_write_atomicity.py` | `9fd5dc9fbcfed1447cbd4dd07759ff736ba17393` | Group Owner-event append-failure rollback |
| `tests/test_reporting_relationship_schema_migrations.py` | `48238ae4f7a310134f30e6f67fa0a9f8a3db96ac` | ReportingRelationship system-event append-failure rollback |
| `docs/implementation/W1_D05_EC06_REGISTRY_RECORD_CREATION_DECISION.md` | `020774871826048177c8522a04aef0e25e01820b` | D05 bounded EC-06 policy-class decision and conditions |

The current RegistryService helper builds `registry:create:{resource_type}:{resource_id}`, actor `SYSTEM`, action `registry.create.{resource_type}`, resource type/ID, supplied scope key and outcome `created`. Each `register_*` method performs record insertion and this append within `repository.transaction()`. Its ten observed values remain: group, company, business, legal_entity, department, employee, role, assignment, principal_identity and reporting_relationship. This source enumeration must not be confused with the narrower D05 EC-06 set.

The D05 EC-06 included set remains exactly eight: group, company, business, legal_entity, department, employee, role and reporting_relationship. `principal_identity` remains EC-01; `assignment` remains deferred. No wildcard is authorized.

The Owner wrapper helper validates the live trusted context and enrolled Owner principal, then wraps the underlying create call and the separate Owner-attributed `registry.owner_write.{resource_type}` append in a repository transaction. The nested Company+Business helper creates both records and appends separate Owner events under one outer transaction. SYSTEM creation events and Owner-attributed events remain distinct.

### 32.2 Direct fault-test evidence

1. **Group Owner-write path:** `test_failed_owner_audit_rolls_back_registry_record_and_system_event` in `tests/test_registry_owner_write_atomicity.py` (line 43) injects failure only when `registry.owner_write.group` is appended. It asserts the Group record and both the SYSTEM `registry.create.group` and Owner `registry.owner_write.group` events are absent from the repository read model. This is a focused Group Owner-wrapper rollback test, not an eight-resource matrix.
2. **ReportingRelationship SYSTEM creation path:** `test_reporting_relationship_record_and_audit_rollback_together` in `tests/test_reporting_relationship_schema_migrations.py` (line 189) injects failure for `registry.create.reporting_relationship` and asserts the relationship and its creation audit event are absent. This is a SYSTEM RegistryService path; it does not test the Owner wrapper's separate `registry.owner_write.reporting_relationship` event.
3. The inspected tests do not directly establish append-then-error, lost acknowledgement, exact read-back, stable source identity, or UNKNOWN handling for either path. No equivalent direct Owner-event fault test was identified in this bounded inspection for the other seven D05-included resource types.

### 32.3 Per-resource Owner-write status

| D05-included resource | Owner wrapper source observed | Direct Owner-event append-failure test in inspected set |
|---|---|---|
| group | `create_group_as_owner` | Yes — rollback test above |
| company | `create_company_as_owner`; also nested Company+Business | Not identified |
| business | `create_business_as_owner`; also nested Company+Business | Not identified |
| legal_entity | `create_legal_entity_as_owner` | Not identified |
| department | `create_department_as_owner` | Not identified |
| employee | `create_employee_as_owner` | Not identified |
| role | `create_role_as_owner` | Not identified |
| reporting_relationship | wrapper exists in current application source | Not identified; existing direct fault test covers SYSTEM creation only |

The nested Company+Business path needs a four-event rollback assertion: Company SYSTEM creation, Business SYSTEM creation, Company Owner-write and Business Owner-write, plus both records. It is not covered by the Group-only Owner wrapper test or the ReportingRelationship SYSTEM test.

### 32.4 Remaining evidence work and disposition

- Add a resource-parameterized Owner-wrapper append-rejection matrix for the eight approved resource types, preserving each resource's own preconditions and exact scope.
- Add dedicated nested Company+Business failure positions for each of its four event appends and prove both records/all prior events roll back together.
- Add append-then-error/lost-ack/UNKNOWN and exact-read-back evidence only under an accepted D02 receipt/recovery contract; do not invent local success semantics before D02 acceptance.
- Keep SYSTEM actor and enrolled Owner employee actor distinct; preserve `principal_identity` in EC-01 and `assignment` as deferred.
- Existing Group and ReportingRelationship tests are positive bounded evidence, not a complete matrix. D05 conditions for per-resource scope/parent validation, D02, D01/D04, Architecture/Security and AD-040 remain open.
- No runtime or test changes were made; no application tests were run; no EC-06 row is declared CONFORMANT.


## 33. EC-07 Company Factory / D09 and Catalog approval — exact Foundation mirror-test coverage (12 December 2026)

**Evidence baseline:** current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`. This section distinguishes domain-artifact/event assertions from the separate Foundation AuditEvent mirror. It records only the bounded tests inspected; absence means not identified in that inspected set, not a repository-wide proof of absence.

### 33.1 Exact source and test heads

| Area | Source blob | Test blob | Relevant source behavior |
|---|---|---|---|
| Company Factory Owner decision | `src/group_operating_systems/strategy/company_factory_owner_decision.py` — `e253ce9152e27d1343473a765b38955c29b98120` | `tests/test_strategy_company_factory_owner_decision.py` — `cda56da82331d8571fb51372de2cc27d60b90197` | Creates immutable decision binding, Foundation approval request and Foundation event `company_factory.owner_decision.create` in one Foundation transaction |
| Workforce preparation | `src/group_operating_systems/strategy/company_factory_workforce_preparation.py` — `961edcb34d86a9f4e70af660e32d993d37c3ab32` | `tests/test_strategy_company_factory_workforce_preparation.py` — `a8427c913b980a78b18ce29eb0f576e906f306a2` | Creates D09 preparation artifact and Foundation event `company_factory.workforce_preparation.create` in one Foundation transaction |
| Workforce fit | `src/group_operating_systems/workforce/company_factory_fit_service.py` — `109f110944a35aa6dec5ec5f3374ba97f592edcf` | `tests/test_company_factory_d09_full_e2e.py` — `ad44fb3427864c448fa44860cd7e9c8c679ed5b0` | Creates immutable fit assessment and Foundation event `company_factory.workforce_fit.assess` in one Foundation transaction |
| Catalog approval | `src/group_operating_systems/catalog/approval_application.py` — `3c44bb503c2c163e1302cc582ec2cc42545e6cdc` | `tests/test_catalog_approval_application.py` — `b7846c15457cd6cf453554efca388c8b8c97ae88` | Creates/updates catalog case and domain event, then appends separate Foundation AuditEvent inside shared Foundation transaction |

### 33.2 Company Factory Owner-decision event

Source `CompanyFactoryOwnerDecisionService.create_request` performs source-chain revalidation, creates the scoped Foundation approval request, persists the immutable Owner-decision binding, then appends:
- action: `company_factory.owner_decision.create`
- resource: `company_factory_owner_decision`
- resource ID: supplied `decision_id`
- actor: `requester_id`
- scope: `business:{business_id}`
- outcome: `draft`
- event ID: deterministic `audit:company-factory-owner-decision:create:{decision_id}`

The principal lifecycle test `test_exact_preflight_requires_independent_review_and_owner_decision` verifies final approval workflow outcomes by querying Foundation audit rows for resource type `approval_request` / request ID. That assertion covers the approval-request lifecycle; it does **not** query or assert the separate `company_factory_owner_decision.create` event. Other inspected Owner-decision tests cover stale readiness, requester/preparer separation and non-Owner final-decision denial, not the exact create-event tuple or append-failure rollback.

### 33.3 Workforce preparation and fit

Workforce preparation source appends:
- action: `company_factory.workforce_preparation.create`
- resource: `company_workforce_preparation`
- resource ID: `preparation_id`
- actor: `actor_id`
- scope: `business:{decision.business_id}`
- outcome: `draft`
- event ID: deterministic `audit:company-factory-workforce-preparation:create:{preparation_id}`

The test `test_d09_preparation_maps_roles_without_workforce_side_effects` verifies the draft artifact, persisted round-trip, exact scope/role mapping and absence of workforce activation side effects. `test_duplicate_preparation_is_rejected_without_second_audit_write` checks only that total Foundation audit-event count does not increase on duplicate rejection. Neither test asserts the exact preparation-event tuple or injects Foundation append rejection / append-then-error to prove artifact+event rollback.

Workforce fit source appends:
- action: `company_factory.workforce_fit.assess`
- resource: `company_workforce_fit_assessment`
- resource ID: `assessment_id`
- actor: `actor_id`
- scope: `business:{preparation.business_id}`
- outcome: `result.status.value`
- reason: semicolon-joined `result.reason_codes`
- event ID: deterministic `audit:company-factory-workforce-fit:{assessment_id}`

The end-to-end test `test_full_company_factory_to_d09_fit_assessment_persists_exact_source_and_policy_chain` verifies the assessment result, provenance references, persisted snapshot and absence of workforce/identity/permission side effects. It does not query or assert the Foundation fit-event tuple, nor inject Foundation append failure. The test's end-to-end name and source-chain coverage must not be interpreted as proof of the separate audit mirror.

### 33.4 Catalog approval event distinction and test boundary

The Catalog application writes its own versioned domain event (`catalog_approval_case_events`) and a separate Foundation AuditEvent. Source paths place case creation/transition and Foundation append within the same shared Foundation repository transaction. Observed Foundation actions include `catalog.approval.case.created`, `catalog.approval.submitted`, `catalog.approval.reviewed`, `catalog.approval.ceo_decision`, `catalog.approval.director_decision`, `catalog.approval.withdrawn`, and the bounded read actions `catalog.approval.case.read` / `catalog.approval.events.read`.

The inspected `tests/test_catalog_approval_application.py` contains four repository-level tests: constructor transaction ownership, case/domain-event persistence, optimistic transition/domain-event persistence, and rollback of a case transition plus domain event when a synthetic exception is raised. It does not instantiate `CatalogApprovalApplicationService`, does not inject failure into `foundation.repository.append_audit`, and does not assert any exact Foundation mirror event. Therefore those tests do not prove cross-store/domain-event + Foundation-event atomicity at the application boundary.

### 33.5 Bounded gaps and safe next work

- Add service-level tests asserting exact Foundation event tuples for Owner-decision create, workforce-preparation create and workforce-fit assess, including actor/resource/scope/outcome/event ID.
- Add append rejection and append-then-error fault tests for each of those three service paths; prove both the immutable artifact and Foundation event roll back together on the shared connection. Keep lost-ack/UNKNOWN semantics gated by accepted D02 receipt/recovery behavior.
- Add Catalog application-service integration fixtures for create and each approved state transition; assert exact Foundation mirror tuple and domain-event rollback when Foundation append rejects or raises after append. Preserve the distinct Catalog domain event stream and Foundation AuditEvent.
- Do not infer production composition, independent witness durability, or complete-history proof from these shared-SQLite reference tests.
- No source/runtime/test changes were made; no application tests were run; no EC-07 row is promoted to CONFORMANT. D02 remains NOT CROSS-DOMAIN ACCEPTED; D01/D04 conditional review, Architecture/Security and AD-040 remain open.



## 34. EC-07 service-level test implementation matrix — exact event and rollback assertions (12 December 2026)

**Purpose:** Convert §33's bounded evidence gaps into an implementation-ready test contract. This section is a test design/evidence plan only; it does not claim tests were added or executed. All source behavior below was rechecked against current `main` `298d551de3e6c2eb998dfac44131bd2e618e6170`.

### 34.1 Shared test rule

For each operation, assert the Foundation `AuditEvent` by exact `event_id` and compare the complete persisted tuple: `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, plus `reason` and `occurred_at` where populated. Do not treat Catalog's domain-event row, approval-request lifecycle events, total audit-event count, or a successful returned domain object as a substitute for the separate Foundation mirror. On append rejection, assert the primary artifact/state and all same-transaction records are absent or unchanged. A fault that appends and then raises is a separate rollback scenario, not a lost-ack/UNKNOWN test; do not infer D02 receipt semantics from it.

### 34.2 Owner-decision creation

Source: `CompanyFactoryOwnerDecisionService.create_request` creates the scoped Foundation approval request, immutable decision artifact and Foundation audit event inside one Foundation repository transaction.

Exact expected mirror:
- event ID: `audit:company-factory-owner-decision:create:{decision_id}`
- actor: `requester_id`
- action/resource: `company_factory.owner_decision.create` / `company_factory_owner_decision`
- resource ID: `decision_id`
- scope: `business:{scope.business_id}`
- outcome: `draft`

Required tests:
1. successful creation asserts the exact event tuple and exact decision/request binding;
2. append rejection leaves no decision artifact, no approval request and no matching Foundation event;
3. append-then-error leaves the same three records absent after transaction rollback;
4. retain the existing workflow test for submit/review/Owner approval, but keep its `approval_request` lifecycle assertions distinct from the create mirror.

### 34.3 D09 workforce preparation

Source: constructor explicitly requires the decision repository, preparation repository, source-chain repositories and Foundation repository to share the same SQLite connection. `prepare` inserts the immutable preparation then appends its Foundation event in the same Foundation transaction.

Exact expected mirror:
- event ID: `audit:company-factory-workforce-preparation:create:{preparation_id}`
- actor: `actor_id`
- action/resource: `company_factory.workforce_preparation.create` / `company_workforce_preparation`
- resource ID: `preparation_id`
- scope: `business:{decision.business_id}`
- outcome: `draft`

Required tests:
1. successful preparation asserts the exact persisted event and the existing no-workforce-side-effect invariants;
2. append rejection leaves no preparation record and no matching Foundation event;
3. append-then-error leaves no preparation record and no matching Foundation event;
4. duplicate preparation remains a separate conflict test; an unchanged audit count alone is not the positive event-tuple assertion.

### 34.4 D09 workforce-fit assessment

Source: `CompanyFactoryWorkforceFitAssessmentService.assess` performs verification, immutable assessment creation and Foundation append inside the shared Foundation transaction.

Exact expected mirror:
- event ID: `audit:company-factory-workforce-fit:{assessment_id}`
- actor: `actor_id`
- action/resource: `company_factory.workforce_fit.assess` / `company_workforce_fit_assessment`
- resource ID: `assessment_id`
- scope: `business:{preparation.business_id}`
- outcome: `result.status.value`
- reason: semicolon-joined `result.reason_codes`
- occurred_at: supplied `created_at`

Required tests:
1. human and AI-agent assessment paths assert their own exact event tuples, without conflating candidate kind with actor identity;
2. append rejection leaves no assessment snapshot and no matching Foundation event;
3. append-then-error leaves no assessment snapshot and no matching Foundation event;
4. retain the current no-identity/no-assignment/no-permission-mutation assertions. These are distinct from the Foundation event assertions.

### 34.5 Catalog approval application

The application constructor enforces the Catalog repository and Foundation repository share one SQLite connection. Catalog writes its own versioned domain event and the Foundation mirror in the same outer Foundation transaction; the two streams must be asserted independently.

| Application operation | Foundation action | Resource/outcome | Actor/scope |
|---|---|---|---|
| `create` | `catalog.approval.case.created` | `catalog_approval_case` / `created` | `context.principal.employee_id`; canonical scope key |
| `submit` | `catalog.approval.submitted` | same resource / resulting case status | employee actor; case scope |
| `review` | `catalog.approval.reviewed` | same resource / resulting case status | employee actor; case scope |
| `approve_as_ceo` | `catalog.approval.ceo_decision` | same resource / resulting case status | employee actor; case scope |
| `approve_as_department_director` | `catalog.approval.director_decision` | same resource / resulting case status | employee actor; case scope |
| `withdraw` | `catalog.approval.withdrawn` | same resource / resulting case status | employee actor; case scope |

The exact event ID is generated per call (`audit:catalog-approval:create:{uuid}` for create and `audit:catalog-approval:{event}:{uuid}` for transitions); tests should capture the inserted event by the exact case/resource and action rather than assume a deterministic UUID. The scope key is `group:{group_id}|company:{company_id or '-'}|business:{business_id or '-'}`.

Required application-service tests:
1. create: assert the Catalog version-1 `created` domain event and separate Foundation `case.created` tuple;
2. each permitted transition: assert version increment, exact Catalog domain event and separate Foundation mirror action/outcome;
3. inject Foundation append rejection and append-then-error at create and transition boundaries; assert case/version/domain-event state and Foundation mirror all roll back to the prior snapshot;
4. assert read actions `catalog.approval.case.read` and `catalog.approval.events.read` remain access-attempt audit records, not domain mutation events or proof of history completeness.

### 34.6 Sequencing and disposition

Implement service fixtures and successful exact-tuple assertions first, then append-rejection and append-then-error rollback scenarios as one EC-07 test package. Keep Catalog create/transition tests separate from repository-only tests. Do not add a lost-ack, UNKNOWN, retry or restart assertion until the accepted D02 receipt/recovery contract specifies the expected result. No D05 action/resource/outcome expansion is proposed. No runtime or test change, application test run, conformance promotion or W1 acceptance is claimed by this test plan.


## 35. EC-07 Owner-decision and D09 preparation audit tests — executed (12 December 2026)

Two existing service test modules now contain new tests against the current service implementations:

- `tests/test_strategy_company_factory_owner_decision.py`: exact persisted Foundation event tuple for `create_request`; append-then-error rollback asserting the immutable decision artifact, Foundation approval request, and mirror event are all absent.
- `tests/test_strategy_company_factory_workforce_preparation.py`: exact persisted Foundation event tuple for `prepare`; append rejection rollback; append-then-error rollback asserting the preparation artifact and mirror event are absent.

The assertions cover event ID, actor, action, resource type/ID, business scope and outcome. The injected append-then-error case deliberately exercises the shared SQLite transaction rollback path. It is not characterized as a distributed lost-ack or D02 UNKNOWN/recovery test.

**Execution status:** the focused GitHub Actions workflow `W1 EC-07 Producer-to-Foundation Mirror Tests` completed successfully for head commit `55eef0147cb4066a4c7a306b8485803ab9aa25cd`; the Owner-decision and D09 preparation test modules both passed. D09 fit and Catalog coverage are recorded in §§36–38 and were included in the same successful workflow. No runtime code changed, no conformance row promoted, and no W1 acceptance inferred.


## 36. D09 workforce-fit Foundation mirror tests — executed (12 December 2026)

The full Company Factory-to-D09 E2E test module now asserts the exact Foundation event tuple for both HUMAN and AI_AGENT fit-assessment paths. Each assertion checks deterministic event ID, actor, action, resource type/ID, business scope, status-derived outcome, semicolon-joined reason codes and supplied `created_at`.

A further test injects Foundation audit append rejection on the HUMAN path and asserts the immutable assessment snapshot and matching Foundation event are both absent after rollback.

These test assertions were executed successfully in the focused GitHub Actions workflow for head commit `55eef0147cb4066a4c7a306b8485803ab9aa25cd`. Append rejection and append-then-error are same-transaction failure cases, not D02 lost-ack/recovery claims. Catalog application-service tests are recorded in §§37–38 and passed in the same workflow.


## 37. EC-07 Catalog application-service mirror assertions — executed (12 December 2026)

Extended `tests/test_catalog_approval_application_service.py` (the existing focused application-service fixture, not the repository-only test module):

- Expanded the test Foundation audit table to retain `resource_type` as well as event identity, actor, action, resource ID, scope and outcome.
- Added one end-to-end application-service test that separately asserts the Foundation mirror for create, submit, independent review, CEO decision and Department Director decision. Each assertion checks the generated event identity prefix, employee actor, exact action, resource type/ID, canonical scope key and status-derived outcome.
- The same test independently asserts the Catalog domain-event sequence `created`, `submitted`, `reviewed`, `ceo_decision`, `director_decision`, and the expected five-row count in each stream.
- Added a create append-then-error rollback assertion proving the case, Catalog domain event and Foundation mirror are all absent.

The existing service fixture's `fail_audit` path inserts the Foundation mirror and then raises, so it specifically exercises transaction rollback after the append side effect. Existing transition append-then-error coverage remains in place.

**Execution status:** the Catalog application-service test module passed in the focused GitHub Actions workflow for head commit `55eef0147cb4066a4c7a306b8485803ab9aa25cd`. The fake Foundation fixture is test-only and does not establish production composition or independent witness durability. No D05 action set expansion or D02 recovery semantics are implied.


## 38. EC-07 append-rejection symmetry completion — executed (12 December 2026)

Added the missing pre-append rejection cases to complement the existing append-then-error cases:

- Owner-decision create: Foundation append rejection now asserts rollback/absence of the immutable decision, scoped approval request and audit mirror.
- D09 workforce fit: added append-then-error rollback alongside the existing append-rejection case; both assert absence of the immutable assessment and Foundation mirror.
- Catalog application service: the test-only Foundation fixture now supports rejection before insert. Added create and submit-transition rejection tests asserting rollback of the case/domain event and preservation of the prior transition snapshot. Existing create and transition append-then-error cases remain.

Together with §§35–37, the service-level test package has positive exact-event assertions and both failure shapes across the Owner-decision, D09 preparation, D09 fit and Catalog paths. All four affected test modules passed in the focused GitHub Actions workflow for head commit `55eef0147cb4066a4c7a306b8485803ab9aa25cd`. This records test evidence only; no runtime changes or conformance promotions are made.


## 39. EC-06 Owner registry event and transaction-fault tests — authored, execution pending (12 December 2026)

Extended the existing SQLite-backed `tests/test_strategy_company_provisioning.py` fixture, which uses a trusted Owner request context and the same Foundation SQLite repository/connection, with three bounded tests:

- Positive tuple coverage for the eight D05-approved resource types: `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, and `reporting_relationship`. Each case independently asserts the deterministic `registry.create.{resource_type}` event with actor `SYSTEM` and the distinct `registry.owner_write.{resource_type}` event with the enrolled Owner employee ID, exact resource identity, source-derived scope key and `created` outcome.
- Append rejection and append-then-error fault injection for each of the same eight Owner wrappers. The injected fault is scoped to the Owner event so the test exercises rollback of the earlier SYSTEM event and registry mutation as well. The assertions check that the record is absent from the SQLite repository read model and that no event remains for that exact resource.
- Compound `create_company_and_business_as_owner()` failure after the Business Owner event has been appended. The test asserts that both records and all Company/Business audit events are rolled back.

The tests intentionally do not include `assignment` (deferred by D05) or `principal_identity` (EC-01), and they do not add update/transfer/merge/delete lifecycle coverage. They are reference SQLite transaction tests, not production-adapter or independent-witness evidence.

**Execution status:** pending the focused `W1 EC-06 Owner Registry Transaction Tests` workflow and the broader persistence/acceptance workflows on the resulting commit. Append-then-error is not described as a distributed lost-ack or uncertain-COMMIT test. D02 acknowledgement/recovery semantics remain gated; no conformance row is promoted and no W1 acceptance is inferred.


## 40. EC-06 focused execution result — passed (12 December 2026)

This section supersedes the execution-pending statement at the end of §39. The dedicated GitHub Actions workflow `W1 EC-06 Owner Registry Transaction Tests` completed successfully for code/test head `93e97c98dc429c2920713a56105b4244592d289a` (run [48998737530](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48998737530)). The job completed all steps successfully, including installation and execution of `tests.test_strategy_company_provisioning` with the new EC-06 cases.

At the same tested head, `Group Operating Systems Reference Persistence Tests` (run [48998737406](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48998737406)) and `W1 EC-07 Producer-to-Foundation Mirror Tests` (run [48998737429](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48998737429)) also completed successfully. The Final Enterprise Batch run [48998737430](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48998737430) was cancelled before completion and is being rerun; no result is claimed for that broader suite yet.

These results establish the stated reference SQLite tests only. They do not prove production adapter durability, independent witness custody, distributed lost-ack/uncertain-COMMIT recovery, D02 acceptance or producer conformance. No row is promoted to CONFORMANT and W1 acceptance is not inferred. Subsequent documentation-only commits do not change the tested code/test tree.


## 41. Final Enterprise Batch Acceptance — passed (12 December 2026)

This section supersedes the pending broad-suite note in §40. The Final Enterprise Batch Acceptance workflow completed successfully on its third attempt at the same code/test commit `93e97c98dc429c2920713a56105b4244592d289a`: **1,052 tests passed, 0 failures, 0 errors, 0 skipped** (run [48998737430](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48998737430), attempt 3). The first two attempts were cancelled while later commits were being pushed; the successful third attempt ran after the code/test branch updates were complete.

Together with §40, the exact tested code/test commit has successful focused EC-06, EC-07, Group Operating Systems Reference Persistence, and Final Enterprise Batch workflows. Later inventory/reconciliation commits are documentation-only; they do not change the tested code/test tree. This is repository test evidence, not D02 acceptance, production adapter proof, independent witness durability, production readiness or W1 acceptance. No producer row is promoted to CONFORMANT.


## 42. FND-039–042 workload authentication Foundation event tests — authored, execution pending (12 December 2026)

Added `tests/test_workload_authentication_audit.py` and the focused workflow `.github/workflows/w1-fnd039-042-workload-auth-tests.yml`. The new SQLite reference-adapter tests directly exercise `FoundationApplication.authenticate_virtual_agent()` and assert the exact persisted Foundation tuple for each source row:

- FND-039: verifier/replay failure; SYSTEM actor, `workload_credential` / `credential_attempt`, `identity:workload`, `denied`.
- FND-040: non-virtual/inactive registered principal denial; SYSTEM actor, `workload_identity` / resolved principal ID, employee scope, `denied`.
- FND-041: missing active role + exact-scope assignment; employee actor, `workload_identity` / principal ID, requested Business scope, `denied`.
- FND-042: successful workload authentication; employee actor, `workload_identity` / principal ID, employee scope, `authenticated`, with the bounded session read back.

The suite also characterizes append rejection and append-then-error for FND-039–041, and verifies FND-042 session plus success-event rollback after reopen for both append rejection and append-then-error. The failure tests intentionally expose the current behavior: an audit append exception propagates instead of the intended public `AccessDeniedError`; the tests do not change that contract. This requires D02/D01/Architecture-Security disposition before any semantic fix. Credential IDs are unique per case so the independent replay-consumption transaction does not mask the intended branch.

**Transaction boundary preserved:** replay consumption commits in its own SQLite adapter transaction before Foundation resolves the principal/assignment. FND-042 session creation and success event share the later Foundation repository transaction. These tests do not claim atomicity across those two boundaries, distributed lost-ack resolution, production persistence, independent witness custody or conformance.

**Execution status:** pending a successful focused workflow run. No result is inferred from the earlier EC-06/EC-07 batch. FND-039–042 remain `WITNESS_REQUIRED`; no producer row is promoted and W1 acceptance is not inferred.


## 43. FND-039–042 first focused CI attempt and test-fixture correction (12 December 2026)

The first `W1 FND-039-042 Workload Authentication Audit Tests` run [48999572134](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999572134) failed in four subtests within the combined FND-039–041 fault matrix. The cause was test-fixture setup: clearing the in-memory assignment map did not delete the already persisted SQLite assignment row, and reinserting the same assignment ID raised `DuplicateRecordError` before the intended authentication branch. The four direct event-tuple tests and both FND-042 rollback/reopen tests passed in that run.

Corrected the fixture on subsequent test commit `deb673a5a6c2b0fb05ba2575d0bad7b6f2f0e361`: FND-041 now requests a distinct unassigned role, while the persisted assignment remains unchanged; FND-039 and FND-040 keep their respective intended pre-assignment branches. The corrected commit has not yet produced a new focused workflow run in the available Actions results. **Status remains execution pending / not yet validated.** Do not count the first run as a pass or infer a pass from the prior EC-06/EC-07 enterprise batch. No runtime code changed.


## 44. FND-039–042 focused CI — passed after fixture correction (12 December 2026)

This section supersedes the pending status in §§42–43. The corrected FND-039–042 focused workflow passed on code/test commit `deb673a5a6c2b0fb05ba2575d0bad7b6f2f0e361`: **7 tests, 0 failures, 0 errors** (run [48999748171](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999748171)). The previously failing FND-039–041 fault matrix now passes for append rejection and append-then-error; all four direct event tuple tests and both FND-042 rollback/reopen cases pass.

At the same code/test commit, Group Operating Systems Reference Persistence Tests passed (run [48999748077](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999748077)) and EC-06 Owner Registry Transaction Tests passed (run [48999748084](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999748084)). EC-07 focused workflow run [48999748136](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999748136) and Final Enterprise Batch run [48999748113](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48999748113) were cancelled while subsequent documentation commits were being pushed; no result is claimed for those runs. The earlier EC-07 pass and 1,052-test Final Enterprise Batch pass at `93e97c9` remain the last successful results for those workflows.

The FND-039–041 tests characterize current behavior where an audit append exception propagates instead of the intended public `AccessDeniedError`; no runtime semantics were changed. The tests establish SQLite reference behavior only, not production durability, independent witness custody, cross-boundary replay/session atomicity, D02 acceptance or producer conformance. FND-039–042 remain `WITNESS_REQUIRED`; no W1 acceptance is inferred.

## 45. EC-08 ToolBroker and TIAApplication source-path revalidation (12 December 2026)

**Revalidation basis:** branch `tia/w1-producer-sink-inventory-batch-20261212`; source files reopened at this branch head. This is a bounded source/test-path review, not a complete dynamic caller census or conformance decision.

### FND-061 — ToolBroker to Foundation sink

**Source:** `src/tia/agents/tool_broker.py` blob `3cf8f1d422fc27115fd5a6146c36df7f95be40b6`; `src/tia/agents/audit_sink.py` blob `e9c66bb7acf0f890dd1426b55e566ae38d01b50e`.

- The broker constructs one metadata dictionary from the execution context: `actor_id=context.worker_id or context.role.role_id`, attempt ID, task ID, correlation ID, exact Scope, tool ID, idempotency key, optional approval reference and payload digest.
- The sink emits only Foundation action `tia.tool.invoke`, resource type `tia_tool_invocation`, resource ID equal to task ID, and one scope key selected Business → Company → Group. It calls the injected repository's legacy `append_audit(AuditEvent)` and generates a fresh random `tia-audit:{uuid4()}` event ID for each call.
- The sink currently duplicates `task_id` in `reason` although it is already the typed `resource_id`. This remains contrary to the bounded D04 EC-08 minimization direction. The sink also serializes idempotency key, payload digest and approval reference without a demonstrated D02 necessity/typed acknowledgement contract. No raw payload or secret bytes are intentionally included.
- The broker writes `started` only after invocation-ledger claim; adapter entry follows only after `started` append returns. The successful adapter path completes the ledger before appending `completed`. Post-entry exceptions transition the ledger to `outcome_unknown`, invoke an optional reconciliation hook, then append the terminal UNKNOWN event. These are distinct operation/ledger/audit steps; none of the event outcomes is a typed Foundation append acknowledgement.
- Early capability-authorizer failure occurs before the broker's `started` event. Foundation authentication/assignment/scope denial evidence belongs to the Foundation authorization boundary; do not fabricate a ToolBroker denial event for that branch.
- The D05 FND-061 disposition is mixed: policy-bound worker READ_ONLY is FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT are WITNESS_REQUIRED subject to their stated controls; the role-only path (role ID as event actor) remains UNKNOWN / NOT_PROVABLE for attributable-actor closure. Do not interpret a role label as an employee/principal identity or imply that this disposition authorizes external adapter activation.

### FND-061 test evidence and remaining gap

- `tests/test_tia_foundation_audit_sink.py` directly checks the sink's action, actor, resource, Business scope, outcome, metadata exclusion and SQLite reopen persistence.
- `tests/test_tia_tool_broker.py` contains a policy-bound worker test checking that the fake audit port receives the authenticated worker ID and attempt ID.
- `tests/test_tia_foundation_authorizer.py` separately exercises Foundation workload authorization and policy-bound worker identity.
- These tests do not compose a real `ToolBroker` → `FoundationRegistryToolAuditSink` → Foundation SQLite repository path. In particular, the inspected set does not prove the persisted event's actor/attempt/scope tuple from one integrated invocation, nor append rejection, append-then-error, caller-owned outer rollback, exact-event read-back, stable retry identity or restart recovery across that integrated path.
- The separate unit tests must not be combined rhetorically into an integrated persisted-event test. A focused integration/fault suite remains a useful future evidence item, but stable identity, typed append outcomes and UNKNOWN/read-back semantics are D02-gated; do not change runtime behavior or claim conformance before the cross-domain contract is accepted.

### FND-062 — TIAApplication helper fan-in

**Source:** `src/tia/application.py` helper constructor row FND-062; current branch reopens the D05 decision `W1_D05_FND062_TIA_APPLICATION_HELPER_ACTION_DISPOSITION_2026-12-10.md`.

- The helper's five supplemental exact actions are `tia.request.list`, `tia.discovery.candidates.list`, `tia.request.transition`, `tia.evidence.list` and `tia.verification.list`. Together with the 17 previously approved exact values, D05 FOUNDATION_ONLY covers 22 exact action values only; it is not a wildcard `tia.*` authorization.
- The five helper calls use the authenticated Foundation-authorized employee actor, Business scope key, source-specific resource type/ID and fixed `completed` outcome. Four are read/list observations whose audit append occurs after data has been read/assembled. `tia.request.transition` appends within the Foundation repository transaction with the version-checked transition.
- Read-after-access failure/lost acknowledgement, random event identity, lack of typed append acknowledgement, and exact transition connection/rollback proof remain D02 concerns. The D05 decision does not decide whether a read result is withheld after append failure.
- `tia.rfq.dispatch` remains the EC-03 ApprovalRequest action and is not evidence of outbound dispatch. FND-061 `tia.tool.invoke` is a separate ToolBroker producer. EC-09 provider/model usage, EC-05 evidence registry/history, EC-10 Group Tool witness and EC-12 SecretAccessAuditEvent remain separate streams.

### EC-08 closure status

No EC-08 row is promoted to CONFORMANT by this pass. The bounded D05 action/actor dispositions are recorded as policy decisions only. FND-061's integrated concrete-sink test gap and D02 identity/acknowledgement/read-back/recovery gaps remain open; FND-062's source-specific read-after-access and transaction proof remain open. D04's accepted ToolBroker minimization objective remains conditional and is not silently implemented here. No runtime code, schema, API, permissions, production composition or producer migration changed.

## 46. EC-09 provider reconciliation, provider usage and model usage source/test revalidation (12 December 2026)

**Evidence basis:** current W1 branch source and tests re-opened at the branch head immediately before this documentation update. This is a source/test-path revalidation only. D05-W1-EC09-001 remains APPROVE-WITH-CONDITIONS for its exact ten Foundation action values; D02 technical contract remains NOT ACCEPTED.

### 46.1 Bounded streams and exact event boundary

The three source/outbox families remain separate:

1. **Provider-attempt reconciliation — FND-063.** `SQLiteTIAReconciliationStore` coordinates the reconciliation case, tool invocation and provider usage reservation using one caller-managed SQLite connection. Terminal case transition and reconciliation audit-outbox insertion share the source transaction. `ReconciliationOutboxRelay` maps only the three D05 exact `tia.provider_reconciliation.*` values. Owner-approved overrun settlement is a distinct branch whose EC-03 approval artifact and approval evidence remain separate from its EC-09 terminal settlement event.
2. **Provider usage — FND-064.** `SQLiteProviderUsageGuard` maintains provider reservation/settlement/release state and a separate provider-usage audit outbox. The shared `ReconciliationOutboxRelay` maps only the three exact D05 `tia.provider_usage.*` values. This stream carries provider metering/receipt metadata; it is not proof of payment authorization or independent provider attestation.
3. **Model usage — FND-065.** `SQLiteModelUsageGuard` maintains a separate LOCAL/FREE Business-scoped model invocation quota/reservation lifecycle and model audit outbox. `SQLiteModelUsageAuditOutboxRelay` separately resolves a role/worker actor, persists the resolved Foundation actor, appends the deterministic event and acknowledges the source row after append/confirmation. Its lifecycle is RESERVED, COUNTED, OUTCOME_UNCERTAIN and RELEASED; model invocation accounting is not provider billing/settlement.

The exact Foundation action values remain:
- Reconciliation: `tia.provider_reconciliation.settle_confirmed_result`, `tia.provider_reconciliation.release_confirmed_not_executed`, `tia.provider_reconciliation.owner_approved_usage_overrun`.
- Provider usage: `tia.provider_usage.reservation_recorded`, `tia.provider_usage.settled`, `tia.provider_usage.released_before_invocation`.
- Model usage: `tia.model_usage.reservation_created`, `tia.model_usage.released_before_invocation`, `tia.model_usage.invocation_counted`, `tia.model_usage.invocation_outcome_uncertain`.

No wildcard action family is approved. EC-03 approval artifacts, EC-08 `tia.tool.invoke`, EC-10 witness records and EC-12 credential/secret lifecycle remain distinct.

### 46.2 Source and composition findings

- `src/tia/agents/reconciliation.py` defines `ReconciliationAuditSink` as an injected Protocol. Inspect/pre-decision/transaction-failure/ambiguous/partial-mismatch calls are not made durable by the terminal outbox merely because that outbox exists. No concrete production implementation for those service-level calls was established in this bounded review.
- `src/tia/agents/reconciliation_outbox.py` implements append-or-confirm using deterministic Foundation event identity and exact immutable content comparison before source acknowledgement. A failed or unconfirmed row remains pending; bounded batch delivery isolates row failures.
- Provider usage `reserve(..., audit_event=None)` and `settle(..., audit_event=None)` permit omission of the audit envelope. Their state/outbox atomicity applies only when the caller supplies the required envelope. Pre-invocation release requires an envelope and validates reservation-bound identity. This leaves caller coverage/composition as a material gap.
- Model usage has its own transactional outbox and relay. `build_tia_agent_runtime` wires the model relay only when the executor is a `RoutedLLMRoleExecutor`; the actor resolver and credential/trust dependencies are injected. The inspected factory is an explicit reference composition, not proof of production deployment or live provider/model activation.
- The three local SQLite source stores and Foundation reference repository do not establish independent failure domains, production backup/restore, separate administrator custody or independent witness durability.

### 46.3 Existing tests and what they prove

**FND-063 / FND-064 —** `tests/test_tia_reconciliation_outbox.py` includes named cases for terminal reconciliation relay, retry after Foundation append-before-ack, cancellation with source row pending, append committed/response lost confirmation, incomplete/duplicate/conflicting read-back rejection, provider-usage settlement/outbox atomicity, append failure pending, distinct pre-invocation release, and payload-free health. `tests/test_tia_reconciliation.py` covers authorization before inspection, SoD, evidence verification, exact coordinated ledger states, no-execution proof, over-reservation rejection, partial failure and ambiguous final-audit behavior. `tests/test_platform_usage.py` covers reservation/settlement policy, idempotency, scope isolation, reopen persistence and outbox acknowledgement transaction ownership. `tests/test_tia_usage_overrun.py` covers Owner approval binding/revalidation, same-connection constraints and rollback scenarios.

**FND-065 —** `tests/test_tia_model_usage_governance.py` covers Business-scoped quota, duplicate attempts, uncertain outcome consumption, exact pre-invocation release identity, persistence/reopen and concurrency. `tests/test_tia_model_usage_audit.py` covers transactional source outbox insertion, worker-bound actor resolution, append-then-transport-error confirmation, unavailable/incomplete/ambiguous/conflicting Foundation reads, source-ack failure/retry, SQLite commit/lost-response cases, restart persistence and bounded batch isolation.

These are substantive reference-adapter test suites. They do not establish that every production provider reserve/settle caller supplies an audit envelope, that the reconciliation service-level Protocol has a concrete production sink, that the relay is scheduled/composed in production, or that the model actor resolver is configured with a production-trusted credential source.

### 46.4 Conformance and closure boundary

No FND-063/FND-064/FND-065 row is promoted to CONFORMANT by this revalidation. Existing source/outbox tests are not a substitute for D02 acceptance, production composition evidence or independent assurance. The following remain open:

- exhaustive producer/caller coverage for optional provider-usage envelopes;
- concrete and attributable service-level reconciliation audit sink or explicit accepted exclusion;
- authoritative production relay and scheduler composition for all three streams;
- trusted model role/worker actor resolver configuration and production credential binding;
- D02 typed acknowledgement, exact immutable read-back, source-ack ambiguity and restart/failure recovery semantics across each actual adapter;
- D01 handling of pending/ambiguous settlement without blind retry;
- D04 minimization/provenance and financial metadata review;
- Architecture/Security failure-domain and trust review; AD-040 independent assurance.

No runtime, schema, API, provider, credential, permission, payment, procurement, production, or deployment behavior changed. No test was run in this documentation-only pass. W1 remains OPEN / BLOCKING W2.



## 47. EC-10 Group Tool execution and witness lifecycle — source/test revalidation (12 December 2026)

**Evidence basis:** the integrated W1 branch `tia/w1-producer-sink-inventory-batch-20261212`; source files and the two governing EC-10 decision/revalidation records were reopened at the branch head. This is a bounded source/test inventory, not a provider assessment, D02 acceptance, complete-history proof, production composition proof or independent assurance.

### 47.1 Bounded policy boundary and separate evidence objects

D05 decision `D05-W1-EC10-001` remains **APPROVE-WITH-CONDITIONS — bounded policy-class boundary only**. Its exact Group Tool outcomes remain `started`, `completed`, `idempotent_replay`, `failed`, and `outcome_unknown`. Its per-event witness lifecycle remains intent `PREPARED`, intent/receipt `COMMITTED`, and local outbox states `PENDING_WITNESS`, `WITNESSED`, `LOCAL_COMMITTED`, `COMPLETED`.

Keep these evidence objects distinct:

1. `PreparedGroupToolAuditEvent` and the local `group-tool-audit/global-v1` append-only hash-chain record.
2. The minimized independent witness intent and its COMMITTED receipt for that exact event.
3. Local outbox state transitions that coordinate the two append boundaries.
4. Local chain verification and the separate `AuditChainAnchor` checkpoint, only where a conforming independent anchor exists.
5. Witness-history manifests/pages/entries/final receipts, which are a separate completeness-proof family.

None of these is a Foundation `AuditEvent`, TIA `tia.tool.invoke`, provider-usage record, or EC-11 recovery-source record. Correlation does not merge the streams or establish one stream's completeness from another.

### 47.2 Current source path and transaction ordering

| Artifact | Branch blob SHA | Bounded observation |
|---|---|---|
| `src/group_operating_systems/tools/audit.py` | `f1c4979277624d51b3f486b5ff0914009285616a` | Immutable payload-free event envelope; canonical minimized witness envelope; SQLite local hash chain and outbox. |
| `src/group_operating_systems/tools/audit_witness.py` | `7a753cd0be1c9bff63be9b239bf675058e76fde9` | Witness Protocol, test-only in-memory store, Foundation-bound authorization contract, append coordinator and recovery methods. |
| `src/group_operating_systems/tools/broker.py` | `9b3dca0d41b21dc260ee48d9b0831a397df3a4a0` | GroupToolBroker requires the witnessed audit sink interface; legacy `record_attempt` is not an accepted substitute. |
| `src/group_operating_systems/tools/foundation_context.py` | `20578eee0258ccf710c76e9a2d5d8a89b7d786af` | Foundation session/context revalidation, exact-scope authorizer and reference composition factory. |
| `src/group_operating_systems/tools/audit_witness_history.py` | `343a11794b87f92730f6dc4cef4581a22dac8c11` | Separate signed manifest/page/checkpoint history verifier and read-only reader. |
| `src/group_operating_systems/tools/audit_anchor.py` | `45b1bb938e08f8e0c5807040e40a8e6f217630ef` | Separate anchor Protocol/coordinator; no concrete production anchor provider identified. |
| `docs/implementation/W1_D05_EC10_GROUP_TOOL_EXECUTION_WITNESS_DECISION.md` | `fe0d50cce369c7c0cfcc3fa8c92a8539df5db305` | Exact D05 bounded outcomes, evidence objects, conditions and non-authorization boundary. |
| `docs/implementation/W1_D02_EC10_GROUP_TOOL_WITNESS_CURRENT_MAIN_REVALIDATION_2026-12-09.md` | `7ebb22fa9b76e4c716e5855e2e8d62d810818825` | Current-main source revalidation; D02 technical acceptance explicitly not granted. |

The observed append sequence is:

1. Foundation-bound authorizer checks the active context and exact scope before local staging or witness I/O.
2. `stage_prepared_event` persists the full permitted payload-free local event envelope in the local outbox as `PENDING_WITNESS`.
3. The coordinator submits only `canonical_envelope()` to the witness. This envelope carries stream/sequence/intent/event identity, scope, hash algorithm/version, previous/event hashes and a digest of the idempotency key; it omits principal/employee/task IDs, raw payload, payload digest and the unhashed idempotency key.
4. The coordinator validates the returned intent against the exact expected envelope, then advances the local outbox to `WITNESSED`.
5. It verifies the local chain, appends the exact prepared event, and the local event insert plus `LOCAL_COMMITTED` outbox transition share the SQLite reference adapter's local transaction.
6. It finalizes the same stable intent ID, validates the exact COMMITTED receipt fields, then advances the local outbox to `COMPLETED`.

The prepared event's sequence/head is optimistic when first created and is rechecked under the local write transaction. The stream is one global `group-tool-audit/global-v1` chain; Group/Company/Business scope remains event data and does not create separate per-Business streams. The local SQLite transaction proves only its own adapter boundary; it does not create a distributed transaction with the witness.

### 47.3 Recovery and failure behavior actually represented in source

- A lost PREPARED or COMMITTED response is resolved by reading the **same** stable intent ID and comparing the exact envelope/event hash and state. A new intent ID is not generated to bypass an unknown outcome.
- `reconcile_outbox` resumes persisted outbox entries in sequence order after restart. It validates/re-resolves the witness intent, verifies the local chain and exact local event, completes the local append/finalization path, and leaves failures unresolved.
- `reconcile_prepared` handles witness-side PREPARED intents separately. If the exact local event is absent, it quarantines/fails closed; it does not reconstruct or replay an absent event from the minimized witness envelope.
- Conflicting intent, stale stream head, invalid receipt, corrupted local chain, missing witness history or unavailable witness blocks progress. A local event with an inconsistent outbox state is not silently accepted.
- The legacy local SQLite `record_attempt` convenience method is explicitly unwitnessed. The broker's required `record_witnessed_attempt` path and Foundation factory composition are intended to prevent treating that helper as independent witness delivery.

### 47.4 Exact test inventory found — execution not inferred

| Test artifact | Branch blob SHA | Named coverage identified |
|---|---|---|
| `tests/test_group_tool_audit_witness.py` | `54a8dd933f75c8feee304f8c2d527111d072645b` | 31 named tests: prepare/finalize lost responses; crash/restart at outbox, witness-prepare and local-commit boundaries; same-intent replay; exact envelope/receipt checks; stale head; concurrency; restart persistence; missing history; quarantine. |
| `tests/test_group_tool_audit_witness_adversarial.py` | `181ea4c4c2eb553b814faafc3d4e6c8f62dc90c1` | 6 named tests: local backup rollback vs witness high-water, scope mutation, truncated witness head, tampered intent, global-chain scope behavior and witness outage during recovery. |
| `tests/test_group_tool_audit_chain.py` | `78c37f6a246d4603c85a6683b0cf8b81ee579727` | 7 named tests: chain verification after reopen, event mutation/deletion, legacy backfill, prepared envelope, local transaction rollback and stale prepared event. |
| `tests/test_foundation_group_tool_audit_adapter.py` | `b13549d970c741809d4a52ee4bbd5a9b0ffc2da4` | 5 named tests: witnessed adapter happy path, Foundation denial before append, coordinator/authorizer binding, factory composition and exact-scope authorization. |

These are 49 identified test methods across four test files. This count is a source inventory only: **no test execution result is claimed in this documentation pass**. The test SQLite witness adapter and in-memory witness store are reference/test implementations, not evidence of production durability or an independent administrative boundary.

### 47.5 Material open conditions and cross-domain boundary

1. **No production witness adapter/provider is selected.** `AuditAppendWitnessStore` remains a Protocol; the in-memory implementation is explicitly a test double. The production/reference factory accepts a caller-supplied witness-store dependency and local audit connection; it does not select, provision or prove a production service, independent database, administrator or failure domain.
2. **No authenticated complete-history contract is integrated into append.** The runtime append-witness Protocol exposes point reads, head, prepare/finalize and `list_prepared`; it does not expose authenticated enumeration of the full committed history or cryptographic verification of the per-event receipt. Structural receipt-field equality is not signature verification or proof of provider authenticity.
3. **History proof is separate and not provider-integrated.** `AuditWitnessHistoryReader` and its signed manifest/page/checkpoint models are not wired into `AuditAppendWitnessStore` or `AuditAppendWitnessCoordinator`; no concrete production history provider or trusted-key bootstrap is established. A signed format alone does not prove completeness, immutable snapshot behavior, key provenance or independent administration.
4. **Anchor remains separate and unimplemented as a production service.** `AuditAnchorStore` is a Protocol. A local valid hash chain or current anchor alone does not prove complete independently retained history.
5. **EC-11 is not a substitute.** `audit_recovery_source.py` and the Independent Audit Recovery-Source Contract concern retained event metadata and restore/recovery proof. Their existence does not establish an EC-10 witness provider, authenticated witness history, or a production recovery source.
6. **Production authorization/composition remains unproven.** The factory's injected Foundation authorizer and caller-supplied ports do not prove production session source, permission provisioning, least-privilege recovery operations, trusted key custody, scheduler/worker composition or deployed runtime wiring.
7. **Required fault/operational acceptance remains open.** D05 calls for evidence around every outbox crash boundary, concurrent writers, stale heads, conflicting intents, witness outage, local backup rollback, exact receipt validation, and safe unknown-outcome/replay handling. Existing deterministic reference tests are positive evidence, but do not satisfy provider/production and cross-domain gates.

**Disposition:** EC-10 remains bounded policy-approved-with-conditions only; D02 technical acceptance remains NOT GRANTED. No EC-10 producer row is declared CONFORMANT. No witness/anchor provider, key, credential, permission, retention period, recovery source, restore/replay authorization, schema/API migration, production deployment or activation is approved. D01 operational handling, D02 protocol/provider/receipt/history integration, D04 records lifecycle advice, Architecture/Security failure-domain and trust review, and AD-040 independent assurance remain outstanding. W1 / Issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 48. EC-11 Recovery, Reconciliation & Evidence-Completeness Proof — source/test revalidation (12 December 2026)

**Evidence basis:** branch `tia/w1-producer-sink-inventory-batch-20261212`; D05 decision, D02 current-main revalidation, recovery source/reader, coverage matrix and test file reopened at this branch. This is a bounded reference-model review, not a concrete source-provider assessment, D02 technical acceptance, production recovery capability, restore authorization or independent assurance.

### 48.1 Bounded D05 proof family and source coverage

D05 decision `D05-W1-EC11-001` remains **APPROVE-WITH-CONDITIONS — bounded recovery-proof evidence boundary only**. EC-11 is a proof/evidence family, not a Foundation AuditEvent action family. Its bounded evidence types are:

- Group Tool `RecoveryRecord` preserving the complete permitted payload-free `PreparedGroupToolAuditEvent` envelope and source/witness provenance.
- Signed `RecoveryManifest` and manifest-pinned `RecoveryRecordPage` enumeration.
- Signed `RecoveryWriteReceipt` and stable-identity write-outcome resolution.
- Signed monotonic `RecoveryCheckpoint` and separately verified epoch-transition lineage.
- `VerifiedRecovery`, recovery-versus-witness reconciliation result, and read-only `RecoveryRestoreAssessment`.

The reference resolution values remain exactly `DURABLE_ACKNOWLEDGED`, `RECEIPT_REQUIRED`, `RETRY_SAME_IDENTITY`, `OUTCOME_UNKNOWN`, and `QUARANTINED`. Restore classifications remain `VERIFIED_MATCH`, `WITNESS_RECOVERY_MISMATCH`, `RECOVERY_WITNESS_CONFLICT`, `LOCAL_DUPLICATE`, `LOCAL_SCOPE_MISMATCH`, `LOCAL_HISTORY_GAP`, `LOCAL_BEHIND_TRUSTED_HIGH_WATER`, `LOCAL_AHEAD_OF_TRUSTED_HIGH_WATER`, and `LOCAL_RECOVERY_CONFLICT`. These are proof/diagnostic states, not permissions.

| Source stream | Current bounded mapping | Status |
|---|---|---|
| Group Tool `PreparedGroupToolAuditEvent` | Recovery record, signed package/manifest, write receipt, checkpoint, reader/verifier and reconciliation/restore reference models | Reference proof only; no independent production source |
| Foundation `AuditEvent` | No Foundation recovery adapter or complete enumeration mapping established | UNKNOWN / NOT_PROVABLE |
| Secret `SecretAccessAuditEvent` | No Secret recovery adapter or complete enumeration mapping established | UNKNOWN / NOT_PROVABLE |

No absence from a Group Tool package may be interpreted as loss or completeness evidence for Foundation or Secret streams. No cross-stream bridge is approved. EC-10 witness evidence remains a separate source: recovery records retain complete event metadata, while witness/anchor evidence addresses ordering, monotonicity and divergence/rollback.

### 48.2 Source and reader implementation boundary

| Artifact | Branch blob SHA | Bounded observation |
|---|---|---|
| `src/group_operating_systems/tools/audit_recovery_source.py` | `9c01daa5e992e851e6f5f12772bfc099f4840016` | Provider-neutral `AuditRecoverySource` Protocol; Group Tool RecoveryRecord/Manifest/Page/WriteReceipt/Checkpoint/Package models; signature verification, reconciliation, restore assessment and write-resolution reference logic. |
| `src/group_operating_systems/tools/audit_recovery_reader.py` | `98b6960f1c9dec870b89dda2235227cd6a5e7f55` | Read-only manifest-pinned page loader with page/page-count bounds, cursor/terminal checks and package verification. |
| `tests/test_group_tool_audit_recovery_source.py` | `2298e2429a22ce57f74b916bdba8c9c193e2f9f8` | Deterministic fake source plus signed proof, pagination, write ambiguity, checkpoint, reconciliation and restore classification tests. |
| `docs/implementation/W1_D05_EC11_RECOVERY_RECONCILIATION_COMPLETENESS_DECISION.md` | `33b01badce25cb03d16566a25add779b1e9db441` | D05 boundary, finite states, conditions and non-authorization. |
| `docs/implementation/W1_D02_EC11_RECOVERY_PROOF_CURRENT_MAIN_REVALIDATION_2026-12-09.md` | `25e5d869d36e8b53fc21e7e355f469b530743e6a` | Source revalidation; D02 technical acceptance explicitly NOT GRANTED. |
| `docs/implementation/W1_1A_RECOVERY_SOURCE_COVERAGE_MATRIX.md` | `870ed9590ad9322e3503eb36db68816a37d7050d` | Distinct Foundation/Group Tool/Secret models and current source-coverage boundary. |

The `AuditRecoverySource` Protocol declares `put_recovery_record`, exact record read, event-ID read, manifest-pinned ordered listing, manifest read and bounded package export. This is an interface only. The inspected test module's `DeterministicRecoverySourceFake` is explicitly test-only; no concrete independently administered durable adapter was identified.

The recovery record binds source ID, Group/Company/Business scope, stream/epoch/sequence, event identity, previous/current hash, canonicalization profile and the complete permitted serialized event envelope. Optional witness provenance (intent ID, receipt digest, protocol version and witness signing-key ID) is all-or-none. It is provenance binding, not authentication of the witness receipt. Payloads, provider bodies, credentials, secrets, aliases and confidential source documents remain excluded.

### 48.3 Verification, write-resolution and restore behavior

- **Package verification:** the signed manifest binds source/scope/stream/epoch, trusted starting checkpoint, sequence range/count, terminal hash, ordered record root and signing-key ID. Verification checks signature/key ID, checkpoint binding, scope, identity uniqueness, canonical record content, contiguous sequence, previous-hash continuity, terminal head and ordered root.
- **Read-only loader:** `load_and_verify_recovery_package` requests one exact manifest ID, pins each page to that manifest/source/stream/epoch/cursor, bounds page size/count, requires advancing cursors and a terminal page reaching the signed manifest head, then invokes cryptographic package verification. These checks verify the supplied package; they cannot make an incomplete, mutable, unavailable or malicious provider complete or durable.
- **Write receipt:** signed `RecoveryWriteReceipt` binds exact record digest, source/scope/stream/epoch/sequence/event identity and `DURABLE` assertion. The signature authenticates the source's assertion under the supplied key; it does not prove physical persistence, independent administration or that the key was independently trusted/retained.
- **Unknown write:** deterministic idempotency identity is derived from the immutable recovery record. Exact FOUND without a valid receipt remains `RECEIPT_REQUIRED`; authoritative NOT_FOUND permits retry only with the same identity and record; unavailable lookup remains `OUTCOME_UNKNOWN`; conflicting content, changed key or invalid/contradictory receipt is `QUARANTINED`. A valid receipt can resolve the exact write assertion but does not unblock append.
- **Checkpoint lineage:** signed monotonic checkpoint binds manifest/root and terminal sequence/hash to the prior checkpoint. New epoch requires separately verified transition lineage; rollback, skipped epochs and checkpoint substitution fail closed.
- **Witness reconciliation:** `reconcile_recovery_with_witness` requires both the recovery package and witness history to have been separately verified before cross-checking scope, sequence, event/intent identity and hash/receipt provenance. It does not itself supply either source or make either source independently durable.
- **Restore assessment:** `assess_restore_state` is diagnostic only. Every result retains `append_blocked=true` and requires a separate authorized restore decision, including `VERIFIED_MATCH`. It does not restore, replay, reset epoch, lower a trusted checkpoint or release the append gate.

### 48.4 Exact test inventory identified — execution not inferred

The current branch test file contains **56 named test methods**. The inspected groups cover:

1. Signed write-receipt binding, tampering, replay resistance and exact key-ID matching.
2. Recovery-to-witness reconciliation, mixed-manifest rejection, event conflicts, high-water mismatch and required receipt provenance.
3. Restore-state classifications: verified match remains blocked, stale/behind local backup, local-ahead history, sequence gap, hash conflict, witness/recovery skew and duplicate identity.
4. Stable write idempotency, authoritative NOT_FOUND same-identity retry, unavailable lookup UNKNOWN, exact FOUND receipt requirement, lost response, changed key, conflicting content and invalid/contradictory receipts.
5. Manifest-pinned pagination, no expansion after later append, signed monotonic checkpoint, rollback/epoch-transition checks.
6. Complete package verification: gaps, missing/reordered/duplicate records, envelope/scope tampering, signature/key/checkpoint failures and canonical serialization.
7. Read-only loader behavior: exact manifest binding, non-advancing cursor and incomplete terminal-page rejection.

This is source/test inventory only. **No test execution result is claimed in this documentation pass.** Deterministic fake storage, supplied test signing keys and test checkpoints do not establish production provider durability, independent key custody, anti-rollback storage, actual backup/restore or independent administration.

### 48.5 Material open conditions and cross-domain boundary

1. **No concrete independent recovery source.** `AuditRecoverySource` remains a Protocol; no production adapter, independently administered store, backup/restore domain or separate administrator boundary is identified.
2. **Provider completeness/durability remain external obligations.** Manifest-pinned reader logic cannot prove immutable snapshot enforcement, authenticated terminal completeness, write/read durability, independent read-back or provider anti-tamper behavior without a conforming provider.
3. **Trusted key/checkpoint bootstrap is not established.** Recovery manifest, receipt and checkpoint keys require separately governed resolution, custody, rotation, revocation and historical verification. Witness and recovery signing keys are not interchangeable by assumption.
4. **EC-10 dependency remains open.** Recovery/witness reconciliation cannot proceed as a trusted completeness result until EC-10 provides independently verified complete witness history and authenticated receipt provenance. The separate history reader does not close the append-witness Protocol gap.
5. **Foundation and Secret coverage remain UNKNOWN / NOT_PROVABLE.** A separate source map, approved mapping and complete enumeration contract are required for each. No inferred bridge or absence-as-loss claim.
6. **D01/D04/Architecture-Security/AD-040 remain open.** Quarantine/UNKNOWN ownership, incident escalation, restore decision separation, retention/legal hold/deletion/export, failure-domain/anti-rollback/key review and independent assurance are not satisfied by the reference code/tests.
7. **No restore authority.** No restore, replay, append unblocking, epoch reset, provider, credential, trust root, retention rule, schema/API activation, deployment or production recovery is authorized.

**Disposition:** EC-11 remains bounded policy approval / Group Tool reference proof models only; production recovery is NOT PROVEN and D02 technical acceptance is NOT GRANTED. No Foundation or Secret recovery coverage is promoted. No EC-11 row is declared CONFORMANT. W1 / Issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 49. EC-12 Secret Access & Credential Material Lifecycle Audit — source/test revalidation (12 December 2026)

**Evidence basis:** W1 batch branch `tia/w1-producer-sink-inventory-batch-20261212`; D05 decision, D02 v1.1 reconciliation draft, D02 current-main revalidation, Architecture/Security review, SecretAccessService, TIA gateway, ToolBroker and three focused test files reopened at the branch head. This is a bounded source/test mapping, not acceptance of the D02 contract, a durable audit implementation, provider assessment, production-readiness decision or independent assurance.

### 49.1 Policy and source-of-record boundary

D05 decision `D05-W1-EC12-001` **APPROVES EC-12 as a standalone policy event class**: Secret Access & Credential Material Lifecycle Audit. It is not subsumed into the generic access/permission-change class. The class covers attempts/outcomes for secret staging/write, activation, retrieval/read, version listing, retirement, authorization denial, not-found, provider failure, audit-evidence failure and uncertain outcome.

The source that made the decision remains authoritative:

1. TIA-local gateway/application denials belong to the TIA gateway/application audit source.
2. Foundation authorization denials belong to the Foundation authorization/audit source.
3. Only requests that reach `SecretAccessService` belong to the separate `SecretAccessAuditEvent` source.
4. One logical attempt crossing multiple sources may be correlated by a trusted correlation/causation reference; source records must not be merged or double-counted.
5. Do not fabricate a SecretAccessAuditEvent for a pre-service rejection, and do not treat its absence as proof that no request occurred. Incomplete mapping remains UNKNOWN / NOT_PROVABLE.

The exact current event model remains a distinct metadata-only `SecretAccessAuditEvent(actor_id, secret_id, scope_key, action, outcome, version_id, occurred_at)` and `SecretAuditPort.record(event) -> None`. It is not Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, or TIA ToolBroker invocation evidence.

### 49.2 Current source path and failure ordering

| Artifact | Branch blob SHA | Bounded observation |
|---|---|---|
| `src/group_foundation/secrets.py` | `95530d21de77a9b40e9d72a4262631b78adc24a2` | SecretAccessAuditEvent/SecretAuditPort, in-memory reference store/policy/audit adapters and SecretAccessService ordering. |
| `src/tia/agents/secret_gateway.py` | `68fd84b53cf0758541dffdbd0371d1630e971d13` | Exact Business alias mapping, task/role capability checks, fresh Foundation authorization and second Secret policy gate. |
| `src/tia/agents/tool_broker.py` | `3cf8f1d422fc27115fd5a6146c36df7f95be40b6` | Distinguishes pre-provider `ToolAdapterNotStarted` from post-entry uncertain adapter outcomes; invocation ledger and separate TIA audit stream. |
| `docs/implementation/W1_D05_EC12_SECRET_AUDIT_DECISION.md` | `b81f5c350bebb28b7f3d0d5fc2af8a9acf383265` | Standalone EC-12 policy boundary, source attribution, minimum metadata and mandatory independent durable anchor before production use. |
| `docs/implementation/W1_D02_EC12_TIA_SECRET_GATEWAY_CURRENT_MAIN_REVALIDATION_2026-12-10.md` | `9c43700654d68dabc6dcb140b1bb915ee379c0f5` | Reconciles current ToolBroker/gateway/service behavior; supersedes stale pre-service and exception-context descriptions. |
| `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` | `a3d603cc331a9e1512954082a5346b5f1fb0347a` | D02 v1.1 review-reconciliation draft, not an accepted cross-department contract. |
| `docs/architecture/ARCHSEC_W1_EC12_TECHNICAL_REVIEW.md` | `ac9e09550a32105d13d9d68fa6f1fd37efc44019` | Architecture/Security review with material closure conditions; does not authorize implementation. |

**SecretAccessService observed ordering:**

- `_authorize` checks exact scope and explicit policy. On denial, `_record_denial` attempts a metadata event, catches audit append failure, logs only a fixed failure code and exception type, suppresses logger-handler failure, then preserves `AccessDeniedError`. This preserves the denial but is only best-effort local diagnostics, not durable denial delivery or the separate operational exception/alert channel required by D01.
- `put_version`, `activate_version` and `retire_version` authorize, mutate the store, then append the terminal Secret event. If append fails, the store mutation may already be persisted while the caller receives an exception. There is no stable operation ID, durable intent receipt, provider status lookup or same-identity resolution API in the current SecretAccessService/SecretAuditPort.
- `retrieve_jit` and `list_versions` read/list from the store before appending the `allowed` event. If that append fails, the service does not return the material/list result, but the internal read/list already occurred. The outer gateway's normalized denial and ToolBroker's `not_executed_before_provider` describe the external adapter boundary, not proof that the Secret store read did not happen.
- A `RecordNotFoundError` path attempts to append `not_found` then re-raises; if that append fails, the append exception may replace the original not-found result. Other provider/storage failures are not uniformly normalized into a SecretAccessAuditEvent outcome.
- The event currently has no event ID, stream ID, sequence, schema version, correlation ID or causation ID; `record` returns no typed COMMITTED/REJECTED/UNKNOWN receipt. The included SecretStore, policy and audit adapters are in-memory references for tests/development, not production persistence.

**TIA ToolBroker → gateway ordering:**

- Pre-start checks include lease/fence, registration, task capability/effect class, idempotency/payload, approval, adapter presence and first Foundation authorization. Some local rejections occur before an invocation-ledger row or TIA audit event exists. Their EC-12 attempt mapping remains an open A1 question; do not manufacture a Secret event for them.
- After `started` and invocation claim, the gateway checks validated context, task and role capability, exact Business scope, registered alias for that Business and a second fresh Foundation authorization.
- A second Foundation/gateway rejection after `started` is `TIASecretAccessDenied`, a `ToolAdapterNotStarted` subtype. The current broker records `not_executed_before_provider`; this is not the generic post-entry `outcome_unknown` branch. This corrects the older pre-service map's stale characterization.
- If SecretAccessService policy denies, the Secret stream records its denial attempt and ToolBroker records its own terminal invocation state. These remain separate records for one logical attempt.
- The twelve integration probes also characterize a terminal TIA audit append/lost-ack case after adapter entry: the invocation ledger may already be `completed`; a same-key retry returns the cached result and records an idempotent replay without a second adapter call. This avoids repeating the provider effect but does not prove exact read-back of the original terminal audit event; the audit-delivery dimension can remain UNKNOWN.

### 49.3 Exact focused test inventory identified — execution not inferred

| Test artifact | Branch blob SHA | Named coverage identified |
|---|---|---|
| `tests/test_secret_provider.py` | `824a426183d73807e202ba2c5f19f40fdd02d9f6` | 12 tests: denial and logging failure; allowed-read append failure; write/activate/retire mutation surviving later append failure; JIT retrieval, rotation, scope isolation, minimization and version-list permission. |
| `tests/test_tia_foundation_secret_gateway.py` | `a3e722f8f256a806890a90dcef9f943648814d0b` | 7 tests: fresh Foundation check, denial before store read, unknown alias, cross-Business rejection, task capability, second deny-by-default policy and material/audit redaction. |
| `tests/test_tia_ec12_broker_gateway_integration_probes.py` | `55dcb94cc8d0eaa9a18f03585ecd39d635061782` | 12 end-to-end probes: pre-start Foundation denial; second Foundation denial after start; Secret policy denial; local alias denial; TIA terminal ack loss; Secret denial append failure; exception-context suppression; successful dual-stream retrieval; adapter failure after retrieval; started-event failure; and terminal TIA ack loss after adapter entry. |

The bounded inventory identifies 31 named tests across these three files. **No test execution result is claimed in this documentation-only pass.** In-memory stores and fake sinks do not establish production durability, durable intent, independent witness/anchor, provider idempotency/status or an operational exception channel.

### 49.4 D02 v1.1 contract and review status

The D02 contract proposes a versioned Secret event envelope with stable event/stream/sequence/schema identity, trusted actor and exact scope, operation ID, source outcome and correlation/causation; a typed append result (`COMMITTED`, `REJECTED`, `UNKNOWN`); separate operation and audit outcomes; durable intent before sensitive mutations; stable-identity provider status/idempotency resolution; and a read-only snapshot-pinned enumeration contract.

The contract also specifies F-01–F-05 fault/conformance cases and A1–A10 reconciliation findings. Its status remains **review-reconciliation draft / NOT ACCEPTED**. The Architecture/Security review is **REVIEWED-WITH-BLOCKERS**, not an accepted cross-department contract. D01 is **ACCEPT-WITH-CONDITIONS for F-01/F-02 operational handling only**; D04 is **ACCEPT-WITH-CONDITIONS within its records remit only**. AD-040 independent assurance remains outstanding.

The open A1–A10 items include: complete TIA-local pre-service denial mapping; trusted actor/role/assignment and exact scope; durable intent/provider idempotency/status and terminal proof; separate denial exception channel; normalized provider failure/UNKNOWN semantics; safe caller-facing wrapper state; governed historical-read and access-history proof; common-mode failure-domain threat model; field-level redaction across all paths; and Foundation denial-preservation/exception evidence.

### 49.5 Material blockers and disposition

1. No durable Secret audit-intent API or typed append acknowledgement exists. Mutation-after-effect ordering remains unsafe to reinterpret; no runtime semantic fix is made before D02/Architecture-Security disposition.
2. No stable event/operation identity, stream sequence, exact read-back or snapshot-pinned complete enumeration is implemented in the current Secret model.
3. Provider/storage failure and not-found append-failure semantics are not complete across every operation; post-effect ambiguity must remain UNKNOWN and must not trigger blind retry.
4. Denial preservation exists for SecretAccessService, but its logger is not the independent D01 exception channel. The D01 operational record does not certify alert delivery, ownership or a separate failure domain.
5. TIA pre-start local rejection coverage remains unresolved; first Foundation denial is a separate Foundation source; second Foundation/gateway denial after start is currently known `not_executed_before_provider`; SecretAccessService events begin only at that service boundary.
6. No production secret provider, durable audit adapter, independent durable anchor, trust root/key custody or exception-channel provider is selected or proven. D05 requires an independent durable audit anchor before production use of secret-material operations.
7. D04 classification/ownership, historical-read authorization, retention/legal hold/deletion/export remain open. Architecture/Security and AD-040 evidence remain required.

**Disposition:** EC-12 is policy-approved as a standalone bounded class, but D02 v1.1 remains NOT ACCEPTED and production Secret audit durability is NOT PROVEN. No EC-12 row is declared CONFORMANT. No runtime/schema/API/provider/permission/credential/key/retention/alert/restore/deployment change is authorized by this revalidation. W1 / Issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED.


## 50. Integrated EC-01–EC-12 closure matrix and W1 package readiness — 12 December 2026

**Purpose and precedence:** this section refreshes §29 using the source-specific revalidations in §§30–49 and the current-main D02 cross-class reconciliation. Where §29 contains an earlier test-search statement superseded by a later exact source/test review (notably FND-039–042), this section and the later section control. This is a package-readiness assessment, not W1 acceptance, D02 acceptance, production conformance or an independent assurance conclusion.

### 50.1 Consolidated event-class disposition

| Event class | Evidence now indexed in this inventory | Bounded evidence result | Remaining material closure work |
|---|---|---|---|
| **EC-01 Identity, Authentication & Session** | §§19, 24, 30; FND-039–042 focused tests/workflow | Direct workload-authentication event tuples and fault characterization now exist for the four targeted rows; exact-head focused run passed 7/7. Replay consumption and later session/success-event transaction remain separate boundaries. | Full trusted principal/employee/worker/assignment binding; all pre-service denial sources; replay/session cross-boundary ambiguity; stable identity, read-back and restart resolution; complete producer coverage. |
| **EC-02 Access, Permission & Authority** | §§17–18 and authorization caller census in the source inventory | Selected direct denial paths preserve public denial results under audit/diagnostic failure; exact caller/action mapping is bounded for identified paths. Injected authorizer composition and dynamic permission values remain unproven. | Complete reachable caller/actor/scope/action census; Owner-only mutation-precondition denials; allowed-path append faults; exact transaction/ack/read-back/restart/concurrency; independent operational exception channel. |
| **EC-03 Approval, Decision & Reserved Authority** | §§18, 20, 25–26, 33–34 | Preparation, approval, DecisionRecord, catalog approval and Owner decision/provisioning streams are kept distinct; targeted EC-07 Foundation mirror assertions exist for selected workflows. | Exact package/case/version/scope; preparer/reviewer/CEO/director/Owner separation; all relevant Foundation mirrors and fault rollback; no inference from preparation/provisioning to final decision or activation. |
| **EC-04 Policy, Governance & Control Configuration** | §§18, 20, 25–26 and D05 source/action schedule | Permission catalogue and SoD policy lifecycle are mapped as distinct policy/governance records; only bounded actions are classified. | Shared governance helper and injected caller composition; exact decision/policy caller values, scope/version and transitions; Owner activation/retirement; evidence-integrity and append/recovery semantics. |
| **EC-05 Evidence, Records & Audit-History Access** | §22 and EC-05 source reconciliation references in the assurance supplement | Content-first evidence registration, metadata/audit transaction, compensation and selected integrity behavior are mapped. Evidence-content records remain distinct from organizational-scope witness streams. | Exact-scope authorization; object-store/SQLite split-commit and orphan/compensation ambiguity; typed receipt/read-back; snapshot/cursor/high-water/complete history; historical-read authorization and D04 records decisions. |
| **EC-06 Registry Create & Owner Structural Writes** | §§21, 28, 32; EC-06 focused workflow | Eight D05-included resources are fixed; SYSTEM create and enrolled-Owner wrapper events are distinct. Focused exact-head workflow passed 21 tests; Group and ReportingRelationship fault cases are directly identified. | Per-resource Owner-event fault coverage; Company+Business four-event rollback; append-then-error/lost-ack/stable identity; parent/scope and SQLite/PostgreSQL parity; do not include deferred assignment or EC-01 principal_identity. |
| **EC-07 Workflow, Task & Operational Output** | §§16, 23, 33–38; EC-07 focused workflow | Five existing Task Output actions remain the only EC-07 set among the injected ports. Targeted Company Factory Owner Decision, D09 preparation/fit and Catalog Approval Foundation mirrors have focused tests; exact-head workflow passed 16 tests. | Concrete configured TaskOutputAuditSink and production composition; complete per-port actor/scope/UoW/receipt/recovery; output idempotency/replay/reviewer separation; Workload Exchange issue-before-audit risk; Company Factory provisioning remains bounded and not formation/launch proof. |
| **EC-08 TIA Commercial Process & Tool Activity** | §§27, 45; FND-061/062 | FND-061 maps exact `tia.tool.invoke`; FND-062 retains 22 exact actions, no wildcard. Broker actor/effect distinctions and source ordering are mapped. | Integrated ToolBroker→concrete Foundation sink persisted actor/attempt/scope/fault proof; role-only actor remains UNKNOWN / NOT_PROVABLE; task ID minimization; read-after-audit ordering and production sink composition; dynamic operational-analysis actions remain UNKNOWN. |
| **EC-09 Provider, Model & Usage Accounting** | §§25, 46; FND-063–065 | Reconciliation, provider usage and model usage remain three separate outbox/relay streams with bounded reference tests and exact ten D05 actions. | Mandatory caller/envelope coverage; concrete service-level reconciliation sink; production relay/scheduler and trusted actor resolver; provider idempotency/status/definitive rejection and ambiguous settlement semantics; independent witness durability. No paid provider use authorized. |
| **EC-10 Group Tool Execution & Witness Proof** | §47 and witness/anchor gap matrix | Bounded event/outbox/witness intent/receipt lifecycle, restart reconciliation and fail-closed states mapped; 49 named tests identified. | Production witness/anchor providers and separate failure domain; authenticated receipt verification and complete committed-history enumeration integrated with append protocol; trusted production key/provider composition and independent durability. |
| **EC-11 Recovery, Reconciliation & Completeness** | §48 and recovery-source coverage matrix | Group Tool-only RecoveryRecord/Manifest/WriteReceipt/Checkpoint reference proof and manifest-pinned reader mapped; 56 named tests identified. Restore assessment remains append-blocked. | Independent durable recovery adapter and provider completeness/anti-rollback; trusted key/checkpoint bootstrap; EC-10 verified witness history; Foundation and Secret recovery mappings remain UNKNOWN / NOT_PROVABLE; actual authorized restore evidence absent. |
| **EC-12 Secret Access & Credential Material Audit** | §49 and D02 v1.1 / D01 / D04 / Architecture-Security reviews | Standalone D05 class and three source boundaries mapped; 31 named tests identified. Secret denial preservation is best-effort locally; reads and mutations can precede terminal audit append. | D02 v1.1 acceptance; durable intent, stable identity, typed receipt, exact read-back and complete history; full TIA pre-service mapping; independent exception channel/failure domain; production secret/audit provider and trust custody. |

**Class-level result:** EC-01–EC-12 all remain **PARTIAL / OPEN** for W1 producer-to-sink acceptance. This does not negate bounded positive test evidence; it means that the applicable complete source population, production composition, typed acknowledgement/read-back/recovery and cross-domain conditions are not all established. No row is promoted to CONFORMANT by this matrix.

### 50.2 Cross-cutting acceptance gates — cumulative, not substitutable

| Gate | Current disposition | Evidence still required before W1 acceptance |
|---|---|---|
| **D02 cross-domain contract** | **NOT ACCEPTED.** Eight R1–R8 adapter/semantic questions remain open; EC-12 v1.1 is a separate review-reconciliation draft, also NOT ACCEPTED. | Approved versioned event/source contract; exact transaction ownership; typed COMMITTED/REJECTED/UNKNOWN semantics; exact-identity read-back and complete enumeration; persisted staged resolution across restart; conflict preservation; producer/port-by-port adoption and fault proof. |
| **D01 operations** | **ACCEPT-WITH-CONDITIONS only within the explicitly bounded decisions**; not blanket EC-01–EC-12 operational acceptance. | Trusted exception/incident ownership and channel, failure isolation, retry/escalation/UNKNOWN handling, operational monitoring and runbook evidence for each applicable stream. |
| **D04 records** | **ACCEPT-WITH-CONDITIONS within its records remit**; not blanket records acceptance. | Source-specific provenance/minimization/ownership; historical-read controls; retention/legal-hold/deletion/export and other reserved records decisions. No values or permissions inferred. |
| **D05 policy boundary** | EC-01–EC-12 finite policy dispositions remain controlling; source-port hold remains in force. | No wildcard or inferred action/resource/outcome expansion. Any new source/class or changed boundary requires the relevant D05 decision. Workforce/talent profile/matching ports remain unclassified. |
| **Architecture/Security** | Bounded internal reviews exist across EC-01–EC-12, but applicable reviews remain conditional / REVIEWED-WITH-BLOCKERS. | Resolve cross-stream, transaction, identity, trust, durability, failure-domain and production-composition blockers; obtain formal disposition rather than treating internal review as independent approval. |
| **AD-040** | External reviewer appointment is **NOT an internal delivery gate** under Owner-approved DEC-GROUP-003. Historical AD-040 scope remains traceability material; no independent assurance/certification is claimed. | Continue documented Owner-led internal source review, adversarial analysis, test execution and integration checks; Owner retains final acceptance. Technical failure-domain separation and durable recovery evidence remain mandatory. |
| **Production composition and independent durability** | **NOT PROVEN.** Reference SQLite/in-memory/fake adapters and CI workflows are not production providers. | Approved production-boundary design plus evidence for provider wiring, trusted identity/key custody, independent witness/recovery/exception failure domains, backup/restore and operational ownership. |
| **Owner-reserved decisions** | Not granted by technical delegation or this evidence inventory. | Any provider/paid service, credentials, key custody, material permission, retention/restore, external commitment, production deployment/cutover or launch requires its applicable authority. |

### 50.3 Exact-head validation and limits

At PR head `2e10701367e46ef17eab4b9189c185de41d962d4`, the following completed successfully:

- FND-039–042 focused workload-authentication: **7 passed** — run `49002178276`.
- EC-06 Owner Registry Transaction Tests: **21 passed** — run `49002178255`.
- EC-07 Producer-to-Foundation Mirror Tests: **16 passed** — run `49002178219`.
- Group Operating Systems Reference Persistence: **399 passed** — run `49002178243`.
- Final Enterprise Batch Acceptance: **1,052 passed, 0 failures, 0 errors, 0 skipped** — run `49002178203`.
- Project Activity Ledger completed successfully.

The final batch log contains Group Tool witness protocol/chain cases and EC-12 Secret provider plus ToolBroker/gateway probes. It does not show the EC-11 recovery-source module or every separately inventoried EC-10/EC-12 file. The 49/56/31 named-test counts in §§47–49 remain source/test inventories, not exact-head execution claims. These runs are repository regression evidence, not AD-040, independent durability, production fault exercises, D02 acceptance or W1 acceptance. They ran on the preceding exact head; this section is a documentation update and requires its own resulting-head CI status to be reported separately.

### 50.4 Package readiness decision and next execution sequence

**Decision:** the W1 evidence index is materially consolidated and suitable for a bounded technical review of the documented evidence and open conditions. It is **not yet ready to be declared W1-acceptance-ready**, because D02 is NOT ACCEPTED, Architecture/Security blockers remain, AD-040 is not assigned/started, several exact producer/port tests and source mappings remain incomplete, and production composition/independent durability are not proven.

The next dependency-safe execution sequence is:

1. Freeze the current evidence baseline and ask no implementation to infer acceptance from the passing enterprise batch.
2. Reconcile each D02 R1–R8 question to exact source paths, failing/positive tests, decision owner and required disposition; retain unresolved semantics as blockers rather than changing runtime behavior.
3. Build one exact producer/port coverage ledger from the 77 direct Foundation constructors and 11 injected/alternate ports, explicitly marking source identity, actor, scope, transaction/UoW, sink, acknowledgement, read-back/recovery, production binding and exact-head test evidence.
4. Complete only safe, policy-preserving test gaps whose expected behavior is already approved. Do not alter ambiguous transaction, audit-failure, UNKNOWN, retry, restore or permission semantics before the applicable D02/D01/D04/Architecture-Security disposition.
5. Complete the consolidated Owner-led internal cross-domain review and evidence challenge; retain AD-040 as historical scope/reference only. Continue non-dependent source/test work, then obtain the Owner's formal W1 acceptance.
6. Re-run the full required package/integration/security/regression suite on the final candidate head, reconcile all findings, then seek the formal W1 acceptance decision. Only after accepted W1 may W2 begin.

**Non-authorization:** no producer migration, W2 start, production provider, credential/key, permission expansion, retention value, external outreach, paid use, restore/replay, deployment, cutover or TIA production activation is authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.


## 51. D02 R1–R8 actionable reconciliation matrix — 12 December 2026

**Purpose:** convert the eight semantic areas in the Owner-Led Architecture/Security challenge into source/test/decision work items. This is a traceability and handoff section, not a semantic decision, code authorization, or acceptance. The controlling review remains `docs/implementation/W1_D02_OWNER_LED_CURRENT_MAIN_REVIEW_2026-12-10.md`; the SQLite-specific evidence remains `docs/implementation/W1_D02_SQLITE_FOUNDATION_AUDIT_REFERENCE_ADAPTER_CONFORMANCE_REVIEW_2026-12-10.md`.

### 51.1 R1–R8 disposition and actionable proof

| ID / semantic | Exact source boundary to inspect | Existing test/evidence boundary | Unresolved semantic / decision owner | Safe work now? | Closure evidence required |
|---|---|---|---|---|---|
| **R1 — stable source identity and preimage** | `src/group_foundation/audit_contract.py`: `FoundationAuditEnvelopeV1.identity`, `source_system`, `source_event_id`; each producer's transition-creation method and persistence boundary; D05's 77 constructor rows and TIAApplication FND-062 callers. | `tests/test_foundation_audit_contract.py`: envelope identity/equality validation; adapter idempotency tests cover reuse of a supplied identity, not whether producers derive/persist it correctly. | The identity pair is only a namespace boundary. D05 + D02 must decide and prove, per source family, authoritative transition ID, namespace ownership, persistence before first append, retry/restart reuse and any derivation preimage/version. No universal hash or substitute ID is approved. | **YES — inventory/source tracing only.** No identity algorithm or producer rewrite. | Per-source transition-to-ID map; proof ID exists before append and survives retry/restart/lost acknowledgement; distinct transitions do not collide; exact producer tests and approved D05/D02 disposition. |
| **R2 — immutable fields, allowlist, canonicalization and versioning** | `src/group_foundation/audit_contract.py`: `FoundationAuditEnvelopeV1.__post_init__` and `canonical_immutable_content`; D04 field/records schedule; D05 producer row field provenance. | `tests/test_foundation_audit_contract.py`: required-field, schema-version, provenance and canonical equality tests. Existing tests establish mechanics, not Group-wide data minimization/classification. | D04 + D02 must approve field purpose/classification and event-class allowlists, identifier/timestamp grammar and byte bounds, canonicalization and compatibility/version rules. EC-08's bounded D04 decision cannot be generalized to all Foundation classes. | **YES — field/source census and prohibited-data test design only.** Do not freeze a new allowlist or schema. | Approved per-class field matrix; canonicalization/version specification; bounds and redaction/minimization tests; evidence that no free-form/prohibited payload enters immutable content. |
| **R3 — transaction-owner binding and caller-UoW composition** | `src/group_foundation/audit_contract.py`: `FoundationAuditAppendPort.append` contract; `src/group_foundation/audit_adapters.py`: `SQLiteFoundationAuditAppendAdapter.append` and `resolve_staged`; `src/ai_group_platform/unit_of_work.py`: `transaction_ref` and transaction lifecycle; UoW factory composition. | `tests/test_foundation_audit_adapters.py`: staged append, forged/mismatched reference, commit/rollback and shared-UoW integration tests. Current coverage proves intended composition in tested setup, not intrinsic ownership of an arbitrary string. | D02 + Architecture/Security must define authenticated owner/connection binding, transaction-reference lifecycle, exact connection participation, nested/savepoint behavior and who alone may resolve. | **YES — composition/call-site census and tests for already specified invariants only.** Do not change the transaction token model. | Contract disposition plus same-connection/UoW proof; tests reject unrelated/reused references and prove caller cannot commit/resolve another owner's transaction. |
| **R4 — begin/commit ambiguity and REJECTED vs UNKNOWN** | `src/group_foundation/audit_adapters.py`: `SQLiteFoundationAuditAppendAdapter.append`, especially standalone `BEGIN IMMEDIATE` failure and exception paths; outer UoW commit outcome path. | `tests/test_foundation_audit_adapters.py`: existing standalone and outer-UoW lost-commit-ack tests; review identifies no focused locked-BEGIN case where the exact identity already exists durably. | D02 + Architecture/Security must confirm REJECTED requires authoritative proof of non-commit; begin/availability failure without exact-absence proof remains UNKNOWN. | **BLOCKED for behavior-changing tests/fixes** until the disposition is recorded. Test fixture design may be prepared but not asserted as approved behavior. | Written semantics; locked-BEGIN + pre-existing durable exact identity test; fault matrix for commit/connection loss; same-identity read-back resolution; no blind retry from UNKNOWN. |
| **R5 — staged receipt restart recovery** | `src/group_foundation/audit_adapters.py`: `_staged_by_transaction`, `append`, `resolve_staged`; persisted outer UoW outcome/receipt boundary in `src/ai_group_platform/unit_of_work.py`. | `tests/test_foundation_audit_adapters.py`: staged commit/rollback and lost outer-commit-ack tests; `test_event_survives_connection_reopen` tests standalone committed-row persistence only, not staged receipt resolution after adapter/process restart. | D02 + Architecture/Security must choose between durable authenticated outer-owner receipt/outcome and safe exact-identity/content reconciliation after restart, or an explicitly narrower contract that disclaims restart-safe staged resolution. | **BLOCKED for semantic implementation/tests** pending the contract choice. Safe to add a test inventory and restart scenario description only. | Approved restart contract; receipt/outcome durability and owner authentication; restart test for committed, rolled-back and ambiguous transaction outcomes; exact read-back and fail-closed UNKNOWN behavior. |
| **R6 — preserve FOUND_CONFLICT and quarantine** | `src/group_foundation/audit_contract.py`: `ExactEventDisposition` and `ExactEventLookupResult`; `src/group_foundation/audit_adapters.py`: `resolve_staged` mapping of `FOUND_CONFLICT`, standalone duplicate handling. | `tests/test_foundation_audit_contract.py`: exact lookup conflict value; `tests/test_foundation_audit_adapters.py`: same-identity/different-content append and lookup coverage. Review finds staged resolution can collapse conflict to generic REJECTED. | D02 + Architecture/Security must define typed conflict propagation through receipt/result boundary, mandatory quarantine/escalation owner and caller obligations. Conflict is not ordinary absence/rollback and never retry permission. | **BLOCKED for API/behavior changes** pending the typed-result and quarantine decision. Existing pure lookup tests can be inventoried. | Approved typed conflict contract; staged and standalone same-identity/different-content tests; proof callers cannot treat conflict as retryable rejection; quarantine/escalation evidence. |
| **R7 — adapter-specific authoritative exact-absence proof** | `src/group_foundation/audit_contract.py`: `ExactEventLookupResult`; `src/group_foundation/audit_adapters.py`: `read_exact` in SQLite and in-memory adapters; any future adapter's authoritative source/partition query. | `tests/test_foundation_audit_adapters.py`: exact match/conflict/absence, concurrent writer and active-transaction UNKNOWN cases. No current enum field carries a snapshot/completeness proof token. | D02 + Architecture/Security must define adapter-specific NOT_FOUND_COMPLETE: authoritative source, consistency/snapshot boundary, partition coverage, replica lag/unavailability and failure behavior. SQLite locking does not generalize to remote stores. | **YES — document current SQLite bounded guarantee and identify absent remote-adapter proofs.** No new adapter or broadened claim. | Adapter-specific proof contract and fault tests; complete source/partition coverage; replica lag/unavailable-source tests; exact identity only; UNKNOWN on incomplete or contradictory evidence. |
| **R8 — exhaustive source/stream and producer-to-sink mapping** | D05 schedule `docs/implementation/W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`; all 77 direct Foundation constructor sites; 11 injected/alternate ports; TIAApplication `_audit` helper fan-in; Group Tool witness, SecretAccess, Task Output and TIA outbox/relay boundaries. | Source inventories §§4–49 and the EC-01–EC-12 closure matrix in §50; named focused workflows cover only their stated bounded classes and are not proof of exhaustive call-site adoption. | D05 owns finite action/resource/outcome and source mapping. D01/D04 retain their bounded operational/records decisions. D02 + Architecture/Security own append/transaction/source-boundary semantics. No relay copy may be counted as a new business event or as another sink's acknowledgement. | **YES — complete static/AST and caller-fan-in census, preserving UNKNOWN and separate populations.** No producer migration. | Reconciled 77-row + 11-port ledger with every reachable caller, actor kind, exact scope, source transaction, sink, receipt, read-back/recovery and exact-head tests; D05 disposition for every in-scope action; no wildcard expansion. |

### 51.2 Test disposition — do not turn gaps into unapproved expectations

1. **Safe now:** source/call-site census, test-name and assertion inventory, call-order tracing, current adapter behavior characterization, and documentation of existing SQLite-only guarantees.
2. **Prepare but do not execute as acceptance tests:** R4 locked-BEGIN with pre-existing exact row; R5 adapter/process restart with a staged receipt; R6 staged conflict propagation/quarantine; R3 unrelated transaction-reference ownership attacks. Their expected public result/API shape must first be approved by D02 and Architecture/Security.
3. **No runtime changes now:** do not change REJECTED/UNKNOWN mapping, receipt shape, transaction-reference model, staged-state persistence, conflict result type, exact-absence proof, producer identity derivation, or field schema before the relevant decision.
4. A passing characterization test proves only the behavior exercised. It does not resolve the contract choice or establish production adapter durability.

### 51.3 Consolidated owners and dependencies

| Decision owner | Required R-items | Required disposition |
|---|---|---|
| **D05** | R1, R8; source-specific action/resource/outcome and actor/scope provenance relevant to R2 | Finite producer/action/source mapping; stable transition identity ownership per producer; no wildcard expansion. |
| **D04** | R2 and records/provenance portions of R8 | Field purpose/classification, minimization, canonical bounds and historical-record boundaries within its remit; no inference beyond accepted conditions. |
| **D02 + Architecture/Security** | R1–R7 and cross-stream boundaries in R8 | Versioned append/ack/read-back/transaction/restart/conflict/absence contract; explicit cross-domain acceptance rather than an internal challenge being treated as approval. |
| **D01** | Operational consequence of R4–R7 and R8 | UNKNOWN handling, reconciliation/exception ownership and bounded operational channel; no blanket approval inferred. |
| **AD-040 historical assurance scope** | Traceability reference across R1–R8; external reviewer appointment waived as an internal gate by DEC-GROUP-003 | No independent assurance claim. The assistant performs documented internal verification; Owner retains final acceptance. Technical controls and independent technical failure domains are not waived. |

### 51.4 W1 closure consequence

R1–R8 are now traceable to concrete source boundaries, existing test boundaries, decision owners, safe-versus-blocked work and closure evidence. **This is progress in review readiness, not closure of the eight requirements.** All R1–R8 remain OPEN; D02 remains NOT CROSS-DOMAIN ACCEPTED; EC-01–EC-12 remain PARTIAL / OPEN; AD-040 external reviewer appointment is not an internal delivery gate under DEC-GROUP-003; no independent assurance claim is made. W1 / Issue #521 remains OPEN / BLOCKING W2. No producer migration, W2 start, production activation or other reserved action is authorized by this section.


## 52. R1 source-identity spot-check — TIA application and model-usage examples

**Scope:** bounded source inspection on the W1 branch. These examples demonstrate why R1 must be decided per source family; they do not establish a universal identity rule or change any D05 disposition.

| Source family | Exact implementation observed | Existing evidence boundary | R1 finding / remaining proof |
|---|---|---|---|
| TIA commercial application / FND-062 | `src/tia/application.py::TIAApplication._audit` constructs `AuditEvent(event_id=f"tia-audit:{uuid4().hex}", ...)` at each helper call. The helper receives actor/action/resource/business scope and writes fixed `completed`; it does not accept a persisted source-transition ID or an explicit correlation argument. | Existing FND-062 caller inventory and EC-08/D02 source-path reviews identify 22 exact action values and the helper fan-in. These are legacy `RegistryRepository.append_audit` calls, not adoption of the typed V1 envelope. | Fresh random ID per helper invocation is not proof that a retry of the same semantic transition reuses the same identity. The exact source transition and persistence-before-append boundary are not represented by this helper signature. Keep R1 OPEN; do not substitute correlation/resource/task IDs or change the helper before D02/D05 disposition. |
| TIA model usage (SQLite) | `src/tia/agents/model_usage_governance.py::SQLiteModelUsageGuard._event` creates `event_id = str(uuid4())`, inserts it into `tia_model_usage_events`, then inserts the same ID as `source_event_id` into `tia_model_usage_audit_outbox` with `outbox_id = f"tia-model-usage:{event_id}"`. The observed method writes the source event and outbox row together on the same connection; lifecycle methods own their transaction boundary. | `tests/test_tia_model_usage_governance.py` covers the model reservation lifecycle; `tests/test_tia_model_usage_audit.py` covers payload-free outbox persistence and relay behavior. PostgreSQL analogue: `src/tia/agents/postgres_model_usage_governance.py::PostgreSQLModelUsageGuard._event`, with the corresponding `tests/test_tia_postgres_model_usage_governance.py` and `tests/test_tia_postgres_model_usage_audit.py`. | The same generated ID is correctly reused between the local event row and its outbox copy once created. That is useful source/outbox linkage, but it does not alone prove that a retried semantic lifecycle transition reuses the same ID rather than creating a second event. Verify caller retry/transaction rollback/commit-ack paths and SQLite/PostgreSQL parity before any R1 conclusion. |
| Typed D02 envelope boundary | `src/group_foundation/audit_contract.py::FoundationAuditEnvelopeV1.identity` returns `(source_system, source_event_id)`; the value object validates non-empty strings but does not generate or persist either identity component. | `tests/test_foundation_audit_contract.py` validates the value-object mechanics; adapter tests validate behavior after an envelope has already been supplied. | Contract type validation is not producer identity proof. R1 must link each accepted producer's source transition to the identity supplied before first append and prove retry/restart reuse. |

### 52.1 Safe next checks

1. Trace each model-usage `_event` caller and its surrounding transaction, including failure/rollback and any retry entry point; compare SQLite and PostgreSQL paths.
2. Trace TIAApplication mutation call sites to determine whether a durable source transition ID already exists before `_audit` is called, without inferring that a random audit ID or ambient correlation ID is sufficient.
3. Add source-specific tests only after the approved R1 identity semantics specify the expected retry/restart behavior. Until then, tests may characterize current behavior but must not label it conformant.

**Disposition:** this spot-check adds source-level evidence to R1 and highlights two distinct patterns: per-call random legacy TIA audit IDs, and a generated model-usage source ID reused by its paired local outbox row. Neither pattern, by itself, closes stable semantic-transition identity across retries/restarts. R1 remains OPEN; no runtime or test code changed; no producer migration or W1 acceptance is inferred.


## 53. Producer and authorization population reconciliation — 12 December 2026

This section reconciles the bounded counts already present in the cross-domain gate, producer inventory and structural revalidation. The counts describe different populations and must not be added together or presented as a single producer total.

| Population | Observed bounded count | What the count means | What it does **not** prove |
|---|---:|---|---|
| Direct Foundation producer constructors | **77 / 21 source files** | Exact `AuditEvent(...)` producer constructor expressions in the bounded D05 source schedule; independently structurally revalidated with a quote/comment-aware balanced-delimiter scan. | Exhaustive repository-wide producer census, dynamic helper expansion, production reachability, D02 conformance or row-level D05 approval. Two exact constructor expressions in `sqlite_repository.py` hydrate stored rows and are not new producer events. |
| TIAApplication helper call expressions | **26** | Calls feeding the shared `TIAApplication._audit` helper; exact source recount in §54 supersedes the earlier 25-call snapshot. | 26 caller expressions, not additional constructors; they feed one helper boundary. |
| TIAApplication finite policy action values | **22** | Exact action values classified FOUNDATION_ONLY in the bounded D05 policy schedule. | A count of constructors or proof that the helper's callers/actor/scope/transaction paths are exhaustive. |
| Injected / alternate audit ports | **11** | Distinct interfaces/event models and alternate source boundaries separately inventoried. | Eleven Foundation AuditEvent producers, a universal sink, or an approved cross-stream bridge. |
| `require_scope` call sites | **43 / 37 source files** | Four direct Foundation access delegations; one Group Tool builder-defined path with only a test caller; 38 injected authorizer Protocol calls without proven concrete Foundation binding. | 43 active Foundation-bound authorization producers. 39/43 do not have established in-repository production Foundation bindings in the reviewed composition. |
| `AccessController.require` calls | **10 / 2 files** | Four direct `FoundationApplication` calls and six `AuthorizedPlatformCommandService` calls through an injected controller whose concrete Foundation binding is unproven. | Complete permission-value census or production composition for the six injected calls. |

### 53.1 Source-to-sink consequences

1. **Foundation direct producers:** retain the 77-row FND schedule as a bounded constructor ledger. For each row, continue tracing the source transition ID, actor namespace, exact scope, resource/outcome, transaction owner, append result, acknowledgement and exact read-back. Do not claim conformance from constructor presence or a green test.
2. **TIAApplication:** treat the 26 helper calls as a separate caller-fan-in ledger. Reconcile the 22 finite action values to their call sites and the actual mutation/read boundary; do not duplicate them into the 77 constructor count.
3. **Alternate ports:** preserve each event model and sink separately: Group Tool witnessed events, SecretAccessAuditEvent, TaskOutputAuditSink, provider/model/reconciliation source outboxes and other injected protocols. A protocol declaration or test double is not proof of production composition.
4. **Authorization calls:** retain the 43 `require_scope` and 10 `AccessController.require` populations as authorization caller evidence, not audit event counts. Resolve each injected caller to a concrete production composition or keep it UNKNOWN / NOT_PROVABLE.
5. **Dynamic values:** exact fixed action values do not close dynamic `permission`, `governance._audit`, `registry.*`, evidence, catalog, output-review or outbox action templates. Each value set needs source caller/configuration evidence and the relevant D05 disposition.

### 53.2 Next safe execution slice

- Build a caller-to-mutation-to-audit-to-transaction ledger for the 26 TIAApplication helper calls, keeping reads, mutations and dispatch-named operations distinct.
- For the 38 injected `require_scope` callers and six injected `AccessController.require` callers, trace only concrete composition evidence; leave unbound Protocols UNKNOWN.
- Reconcile the 11 alternate ports against their existing EC-07–EC-12 inventories without coercing event models into Foundation.
- Expand only source-level inventories and characterization evidence until D02/D04/D05/D01 owners disposition the relevant semantics. No runtime changes, producer migration, permission changes, or new acceptance expectations are authorized by this section.

**Disposition:** population boundaries are clearer and cross-count inflation is prevented. The underlying census remains bounded, several caller/composition populations remain unresolved, all EC-01–EC-12 remain PARTIAL / OPEN, R1–R8 remain OPEN, D02 remains NOT CROSS-DOMAIN ACCEPTED, AD-040 external reviewer appointment is not an internal delivery gate under DEC-GROUP-003; historical scope remains traceability material and no independent assurance claim is made. W1 / Issue #521 remains OPEN / BLOCKING W2.


## 54. TIAApplication helper fan-in — exact source re-count and call-order review

**Inspected source:** `src/tia/application.py` on this branch (file blob `ff3bbe5f870c07faa3b79c81bc772ad79c3574f5`). A direct scan of the current source finds **26 syntactic `self._audit(...)` call expressions**, not 25. The previously recorded 25-call count in §53 / the 10 December gate is therefore stale for this branch snapshot and must not be repeated as the current count. The 22-action policy-value statement is a different population and is not validated by counting call expressions.

### 54.1 Reconciled 26 call expressions

| Source line(s) | Application operation / audit action | Observed call ordering | Lexical Foundation transaction at append site |
|---:|---|---|---|
| 124 | Create trade request — `tia.request.create` | Persist TIA request, then audit | Yes |
| 132, 140, 164 | List/get trade requests and discovery candidates — `tia.request.list`, `tia.request.read`, `tia.discovery.candidates.list` | Read/filter records, then audit | No |
| 183 | Transition trade request — `tia.request.transition` | Save versioned transition, then audit | Yes |
| 269 | Create counterparty — `tia.counterparty.create` | Create record, then audit | Yes |
| 277, 293 | Get counterparty / list evidence — `tia.counterparty.read`, `tia.evidence.list` | Read/filter records, then audit | No |
| 311 | Add evidence — `tia.evidence.add` | Add evidence, then audit | Yes |
| 322 | Run discovery — `tia.discovery.run` | Invoke discovery service/adapter, then audit | Yes |
| 363 | Reject discovery candidate — `tia.discovery.run` | Update candidate status, then audit | Yes |
| 384, 388 | Accept discovery candidate — `tia.counterparty.create`, `tia.discovery.run` | Create counterparty and update candidate, then append two audit events | Yes, shared lexical block |
| 404, 405 | Website inspection — `tia.evidence.add.website_inspection` (inside record loop) and `tia.website.inspect` | Inspect and iterate returned evidence, append one event per evidence record, then append inspection event | Yes |
| 429 | Record verification — `tia.verification.record` | Persist verification, then audit | Yes |
| 441 | List verification checks — `tia.verification.list` | Read records, then audit | No |
| 461 | Create RFQ — `tia.rfq.create` | Create RFQ, then audit | Yes |
| 471 | Read RFQ — `tia.rfq.read` | Read RFQ, then audit | No |
| 518 | Submit RFQ for approval — `tia.rfq.submit_for_approval` | Foundation approval request create/submit occurs earlier; RFQ transition is saved and audited afterward | Yes for RFQ save + audit; earlier approval operations are separate calls/boundaries |
| 530 | Receive offer — `tia.offer.receive` | Invoke offer-intake service, then audit | Yes |
| 543 | List offers — `tia.offer.read` | Read offers, then audit | No |
| 562 | Analyze offers — `tia.analysis.run` | Run commercial analysis, then audit | Yes |
| 584 | Record offer risk review — `tia.risk.review` | Persist risk review, then audit | Yes |
| 599 | Run/reuse operational assessment — conditional `tia.operational_analysis.run` or `tia.operational_analysis.reuse` | Run assessment, then audit | Yes |
| 622 | Generate report — `tia.report.generate` | Generate report, then audit | Yes |

**Count reconciliation:** 26 source expressions = 18 append sites lexically inside a `FoundationRepository.transaction()` block + 8 append sites outside such a block. The website-inspection evidence append at line 404 is one source expression inside a loop and may execute more than once per method invocation. The operational-assessment call at line 599 selects between two action strings; it remains one source expression.

### 54.2 Source facts and unresolved transaction boundaries

1. `TIAApplication._audit` creates a fresh `tia-audit:{uuid4().hex}` event ID for each helper invocation, writes actor/action/resource/business scope and appends through `foundation.repository.append_audit`. The helper signature accepts no source-transition ID or explicit correlation ID.
2. Eight read/list call sites append only after obtaining/filtering the returned records and are outside the visible Foundation transaction block. This documents post-read audit ordering; it does not prove a durable read receipt or complete-history acknowledgement.
3. Eighteen call expressions are lexically inside a Foundation repository transaction. This does **not** by itself prove that each TIA domain repository/service shares the same physical connection/UoW or that the audit append and source mutation have one atomic commit. That must be proven from concrete repository construction and transaction ownership.
4. `submit_rfq_for_approval_as` creates/submits the linked Foundation approval request before entering the later RFQ save/audit transaction. Do not represent the approval request, RFQ transition and helper audit as one atomic source transaction without additional evidence.
5. Discovery and website inspection invoke service/adapter work inside the lexical Foundation transaction. The nature, reversibility and external side effects of those adapters require separate source/composition inspection; do not infer rollback of effects outside the Foundation connection.
6. The source uses different authorization permission strings and audit action strings in several paths (for example, request-read authorization versus request-list audit). Preserve both values in the caller ledger; do not normalize them into one action.

### 54.3 Test coverage reconciliation

The inspected `tests/test_tia_application.py` has three test methods. The positive test `test_actor_is_derived_from_trusted_context_and_audited` creates a trade request, reads it back, and asserts that `tia.request.create` and `tia.request.read` appear. The other two tests cover forged-context rejection before TIA write and cross-Business read denial. This is useful focused authorization evidence, but it does not exercise all 26 helper call expressions, their transaction-sharing assumptions, post-read audit failures, retry identity, adapter side effects, or the RFQ split boundary.

### 54.4 Safe follow-up

- Reconcile the stale 25-call inventory entry to the observed 26 source expressions and separately validate the exact policy-action value set against D05's approved finite dispositions.
- Inspect TIA repository/service constructors and test fixtures to prove or disprove shared-connection participation for each of the 18 lexical transaction sites.
- Add a method-by-method call ledger for all 26 expressions, distinguishing reads, state changes, adapter calls, and multiple audit events emitted by one operation.
- Prepare characterization/fault-test proposals for read-then-audit failure, mutation/audit atomicity, RFQ approval split, and retry identity. Do not assert new acceptance behavior until D02/D05/D01 owners disposition the semantics.

**Disposition:** the TIA helper fan-in is now reconciled to 26 syntactic call expressions for the inspected branch source, with 8 post-read/out-of-block sites, 18 lexically transaction-wrapped sites, and focused tests that cover only a small subset. R1 and R8 remain OPEN; no runtime or test code changed; no producer migration or W1 acceptance is inferred.


## 55. TIA transaction composition — test wiring and production boundary

The TIA application test fixtures inspected for this reconciliation construct two distinct persistence populations:

- Foundation: `InMemoryRegistryRepository` passed to `FoundationApplication`.
- TIA domain records: multiple SQLite repositories (trade requests, counterparties, evidence, discovery, verification and other domain repositories) constructed over a separate `sqlite3.connect(":memory:")` connection.
- `TIAApplication._audit` appends to `foundation.repository`; the TIA domain repositories use the SQLite connection supplied separately to their constructors.

This is directly visible in `tests/test_tia_application.py`, `tests/test_tia_end_to_end.py`, `tests/test_tia_reporting_application.py`, `tests/test_tia_phase5_application.py` and `tests/test_tia_analysis_risk_application.py`. In those fixtures, a `foundation.repository.transaction()` block does not establish one physical SQLite transaction spanning the TIA domain repositories and Foundation audit store: the Foundation repository is in-memory, while TIA state is held on a separate SQLite connection.

The separate TIA SQLite repositories do share their supplied TIA connection in these fixtures. That proves TIA-to-TIA repository sharing in the tested setup; it does not prove atomicity with Foundation audit persistence.

The current composition review also records:
- `create_app()` can accept an injected `tia_application` and checks that its Foundation object is the same injected Foundation application.
- The module-level ASGI object is created by `app = create_app()` without a TIA application, so that default app does not register TIA routes.
- Bounded exact-constructor search found TIAApplication construction in tests only; no non-test in-repository TIAApplication/API composition root was identified. External deployment wiring remains UNKNOWN, not disproven.

### 55.1 Consequences for W1 evidence

1. The 18 lexical transaction-wrapped call expressions in §54 must not be described as cross-store atomic mutation-plus-audit evidence on the strength of the existing test fixtures.
2. Existing passing TIA tests establish behavior in their tested in-memory Foundation / separate SQLite TIA composition. They do not establish production repository wiring, a shared UoW, atomic commit across both stores, or a durable audit receipt.
3. The eight read/list call sites remain post-read audit paths. In the inspected fixture, data is read from the TIA SQLite store before the audit append is made to the in-memory Foundation store.
4. Any future cross-store transaction claim requires a concrete, non-test composition and an explicit transaction protocol that covers both stores; no such production composition is identified by the bounded source review.
5. Do not create or activate a production composition root as an incidental W1 repair. TIA production integration remains gated by the project sequence and reserved approvals.

### 55.2 Required closure evidence

- Exact non-test composition root and repository/connection wiring, if one exists; otherwise record production composition as UNKNOWN.
- Per-source mutation transaction ownership, including whether the TIA record store and audit store participate in one transaction or require a separately approved outbox/saga protocol.
- Fault tests that distinguish source mutation committed / audit failed, audit committed / source mutation failed, and ambiguous acknowledgements; tests must use the actual approved composition rather than an in-memory substitute.
- Typed append receipt, exact identity read-back and restart/reconciliation proof under the accepted D02 contract.

**Disposition:** current TIA test fixtures do not prove atomicity between TIA domain persistence and Foundation audit persistence; non-test production TIAApplication composition remains NOT IDENTIFIED / UNKNOWN in the bounded review. This strengthens the R3/R4/R8 evidence gap; it does not authorize a composition change. R1–R8 remain OPEN; no runtime or test code changed.


## 56. Revalidation of the 11 injected audit-port composition searches — 12 December 2026

This section refreshes the exact service-constructor search for the 11 ports previously inventoried in `W1_D02_11_AUDIT_PORTS_CURRENT_MAIN_REVALIDATION_2026-12-10.md`. The search was run against the repository code-search index using each exact constructor expression. Results below are bounded search evidence, not proof that no factory, alias, reflection, dependency container, external launcher or hosted wiring exists.

| Port / service | Exact constructor search result | Test/composition evidence surfaced | Current production disposition |
|---|---|---|---|
| WorkloadExchangeAuditSink / `CloudRunWorkloadCredentialExchange` | Two test files only | `tests/test_cloud_run_workload_identity.py`; `tests/test_cloud_run_workload_credential_contract.py`; both inject fake audit implementations | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| TaskCreationAuditSink / `TaskCreationApplicationService` | Three test files only | `tests/test_task_creation_application_service.py`; `tests/test_d01_integrated_task_cycle.py`; `tests/test_venture_approved_draft_task_creation.py`; test audit objects are injected | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| TaskTransitionAuditSink / `TaskLifecycleApplicationService` | Four test files only | `tests/test_human_talent_registry.py`; `tests/test_agent_capability_registry.py`; `tests/test_d01_integrated_task_cycle.py`; `tests/test_task_lifecycle_application_service.py` | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| TaskOutputAuditSink / `TaskOutputApplicationService` | Two test files plus prior inventory-document matches | `tests/test_task_output_application_service.py`; `tests/test_d01_integrated_task_cycle.py`; tests inject local audit fakes | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN; exact five EC-07 actions remain D05-bounded |
| HandoffAuditSink / `TaskHandoffApplicationService` | Two test files only | `tests/test_task_handoff_workflow.py`; `tests/test_d01_integrated_task_cycle.py`; test audit objects are injected | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| OperationsReadAuditSink / `OperationsQueryApplicationService` | One test file plus prior inventory-document match | `tests/test_operations_query_service.py`; test Audit fake is injected | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| EvaluationRunAuditSink / `DepartmentEvaluationRunner` | Two test files | `tests/test_department_evaluation_runner.py`; `tests/test_d01_all_suite_evaluation_acceptance.py`; test runner composition | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN |
| TalentProfileAuditSink / `HumanTalentProfileService` | One test file | `tests/test_human_talent_registry.py`; ProfileAudit fake is injected | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN; port remains UNCLASSIFIED |
| AgentCapabilityProfileAuditSink / `AgentCapabilityProfileService` | One test file | `tests/test_agent_capability_registry.py`; ProfileAudit fake is injected | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN; port remains UNCLASSIFIED |
| TalentMatchAuditSink / `HumanTalentAssigneeVerifier` | One test file | `tests/test_human_talent_registry.py`; verifier composed in test with local audit implementation | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN; port remains UNCLASSIFIED |
| AgentCapabilityMatchAuditSink / `AgentCapabilityAssigneeVerifier` | One test file | `tests/test_agent_capability_registry.py`; verifier composed in test with local audit implementation | NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / UNKNOWN; port remains UNCLASSIFIED |

### 56.1 What this search establishes — and does not establish

1. The exact-name constructor searches surfaced test compositions only for all eleven services; they did not surface a non-test in-repository constructor call for any of the eleven.
2. The tests demonstrate local service wiring and behavior with injected fakes/test sinks. They do not establish a concrete production sink, authoritative stream, source-stable event identity, typed append receipt, durable acknowledgement or restart read-back.
3. For Task Creation, Task Transition, Task Output and Handoff, service-level shared transaction contexts and repository-connection checks do not prove that the injected audit sink participates in the same physical transaction.
4. For Operations Read and Evaluation Run, audit ordering remains consequential: read audit follows result assembly; evaluation start/completion audit brackets execution and run persistence without a declared shared transaction/typed receipt.
5. For Talent Match and Agent Capability Match, successful audit calls follow capacity/slot reservation in the inspected verifier paths; no explicit transaction context joins reservation and audit delivery. A sink exception therefore remains a source-side effect ambiguity requiring D01/D02 treatment.
6. For Workload Exchange, the earlier source review remains material: the broad exception path includes the post-issuance `issued` append and can attempt a contradictory `denied` audit after a credential may already have been issued. This is a characterization finding, not an authorized behavior change.
7. These search results do not prove global absence of production wiring. External deployment composition and unindexed factories remain UNKNOWN.

### 56.2 Dispositions preserved

- WorkloadExchangeAuditSink remains deferred as a candidate EC-01 source; no inclusion is inferred.
- TaskCreationAuditSink, TaskTransitionAuditSink, HandoffAuditSink, OperationsReadAuditSink and EvaluationRunAuditSink remain outside the approved EC-07 action boundary.
- TaskOutputAuditSink remains included only for the five exact EC-07 actions already recorded in D05; its production sink and durable acknowledgement remain UNKNOWN / NOT_PROVABLE.
- TalentProfileAuditSink, AgentCapabilityProfileAuditSink, TalentMatchAuditSink and AgentCapabilityMatchAuditSink remain UNCLASSIFIED / D05 DECISION REQUIRED.
- No injected Protocol is counted as a Foundation AuditEvent producer, no event models are unified, and no cross-stream bridge is inferred.
- D02 R1–R8 remain OPEN; EC-01–EC-12 remain PARTIAL / OPEN; AD-040 remains NOT ASSIGNED / NOT STARTED; W1 / Issue #521 remains OPEN / BLOCKING W2.

**Method and execution boundary:** exact constructor-name repository searches and review of the already identified source/test paths only. No application test suite was rerun for this section. No runtime, schema, API, permission, producer, sink, provider, credential, retention, external action, production composition or phase-acceptance behavior was changed or authorized.


## 57. Exact-head CI closure after §56 — 12 December 2026

Candidate documentation head: `4a8d3a0cfec7769470de0ffc82cc43f9355cadf2`.

All seven visible PR workflows completed successfully on this exact head:

| Workflow | Run | Result |
|---|---:|---|
| Final Enterprise Batch Acceptance Tests | [49004741091](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741091) | PASS — **1,052 passed, 0 failures, 0 errors, 0 skipped** |
| W1 EC-06 Owner Registry Transaction Tests | [49004741060](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741060) | PASS |
| W1 EC-07 Producer-to-Foundation Mirror Tests | [49004741085](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741085) | PASS |
| W1 FND-039–042 Workload Authentication Audit Tests | [49004741127](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741127) | PASS |
| Group Operating Systems Reference Persistence Tests | [49004741125](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741125) | PASS |
| Project Activity Ledger | [49004741073](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004741073) | PASS |
| Project Activity Ledger (subsequent ledger run) | [49004786786](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49004786786) | PASS |

The Final Enterprise job log states: `Ran 1052 tests`, `OK`, and `FINAL ENTERPRISE ACCEPTANCE: PASS | tests=1052 | failures=0 | errors=0 | skipped=0`. It explicitly states: `TIA tests are excluded. This batch validates D01-D09 and shared enterprise foundations.`

### 57.1 Evidence boundary

1. These are completed repository workflow results on the exact candidate head; the Final Enterprise result is supported by the completed job log, not merely a workflow status label.
2. The batch does not execute TIA tests. It therefore does not close the TIA-specific producer, application composition, D02 adapter or W1 evidence gaps.
3. Successful focused EC-06/EC-07/FND-039–042 workflows remain bounded to their test fixtures and source paths; they do not establish production sink composition, independent witness durability, D02 typed receipt conformance or cross-domain acceptance.
4. No row is promoted to CONFORMANT by this CI result. EC-01–EC-12 remain PARTIAL / OPEN; D02 R1–R8 remain OPEN; AD-040 remains NOT ASSIGNED / NOT STARTED; W1 / Issue #521 remains OPEN / BLOCKING W2.
5. No runtime or test code changed in this documentation update; no phase acceptance, merge, deployment, producer migration, provider activation or external action is authorized.

**Disposition:** exact-head repository CI is GREEN for the seven visible workflows at `4a8d3a0cfec7769470de0ffc82cc43f9355cadf2`. This is a regression/acceptance test result within the stated suite boundary, not W1 acceptance.


## 58. Injected audit-port source/test assertion reconciliation — 12 December 2026

This section adds a bounded assertion-level review of the previously inventoried injected audit ports. It distinguishes (a) code ordering, (b) same-connection transaction composition, (c) what the focused tests actually assert, and (d) what remains unproved. Source/test references below are on this branch. This is characterization only.

### 58.1 Task Output — strongest local transaction/fault evidence, still not Foundation conformance

Inspected:
- `src/group_operating_systems/tasks/outputs.py`
- `tests/test_task_output_application_service.py`

The service wraps submit, review-queue read and review operations in its injected `transaction_context`. Its constructor verifies that task, execution-contract and output repositories expose the same connection. Submit persists or reuses the output and then calls `record_task_output_event`; review saves the updated output and then calls the sink. The review-queue path filters the queue and then records `output.review_queue.read` before returning.

The focused tests provide more than happy-path assertions:
- submit persists a digest/evidence-backed record and checks `output.submit`;
- replay with the same key returns the same record and changed content conflicts;
- authorization/evidence and contract failures prevent the relevant write/audit;
- queue results are reviewer-filtered and the queue-read action is asserted;
- audit failure on a new submit leaves no output row and closes the SQLite transaction;
- audit failure on replay preserves the pre-existing output;
- audit failure on review leaves the prior submitted status/version intact.

These tests establish rollback behavior for the service's SQLite source repositories under the test's shared connection and transaction factory. They do **not** establish that an injected production audit sink shares that physical connection, that it writes a Foundation AuditEvent, that it returns a typed durable receipt, or that the receipt can be read back after restart. The source constructor's connection check covers task/contract/output repositories, not the audit sink.

**Disposition:** retain Task Output's D05-bounded five-action inclusion only. Do not promote the port to a configured Foundation producer or infer cross-store atomicity. The test rollback evidence is local service/UoW evidence, not D02 acceptance.

### 58.2 Task Creation — local rollback assertion; sink participation remains external to connection checks

Inspected:
- `src/group_operating_systems/tasks/application.py`
- `tests/test_task_creation_application_service.py`

The service checks task and execution-contract repositories share a connection, then creates the task, attaches the contract and calls `record_task_created` inside the injected transaction context. The focused test `test_audit_failure_rolls_back_task_and_contract` injects a failing audit fake and asserts both source records are absent afterward. The positive test asserts the task, contract and one audit-fake event are present.

This proves the fake's exception aborts the source transaction in the test composition. It does not prove a concrete production sink is enlisted in that same transaction or has durable Foundation acknowledgement. The service's repository identity check does not inspect the sink's connection.

**Disposition:** Task Creation remains outside EC-07; no Foundation producer equivalence or production composition is inferred.

### 58.3 Task Handoff — transaction context around source state and sink call; focused assertions are not a full fault matrix

Inspected:
- `src/group_operating_systems/tasks/handoffs.py`
- `tests/test_task_handoff_workflow.py`

The service checks its task, execution-contract and handoff repositories share a connection. Create and respond/transition operations call the handoff audit sink from within the injected transaction context after the relevant repository create/save. The focused tests assert successful handoff state and event metadata, scope/owner/evidence guards, and status transitions.

The reviewed test excerpts do not establish a sink that participates in the source connection, a durable receipt, restart read-back, or a complete audit-failure matrix for each create/transition outcome. A shared transaction factory plus repository connection checks is not proof that the injected sink is enlisted.

**Disposition:** Handoff remains outside EC-07. No new handoff action, receiver acceptance or escalation event class is added.

### 58.4 Operations Read — audit occurs inside the declared source transaction context, but the context is not a durable witness

Inspected:
- `src/group_operating_systems/operations/query_service.py`
- `tests/test_operations_query_service.py`

Task and handoff reads/list operations obtain records and call the read audit sink inside the injected transaction context. Service-catalog filtering occurs before entering that context and its audit call. The workload report builds its aggregates and audits within the context. The tests assert exact-scope authorization, no audit after authorization denial, and expected operation/result-count metadata.

The test audit object is an in-memory fake. The assertions do not inject an audit failure after a successful read, prove a durable read receipt, prove sink enlistment in the repository transaction, or exercise restart recovery. Thus the source ordering is better characterized than “audit after return”, but it remains insufficient for D02 completeness and durable acknowledgement.

**Disposition:** Operations Read remains outside the approved EC-07 action boundary. Do not infer a complete-history/read-receipt guarantee.

### 58.5 Evaluation Run — start/completion/replay audit brackets execution and persistence

Inspected:
- `src/group_operating_systems/evaluation/runner.py`
- `tests/test_department_evaluation_runner.py`

The runner records `evaluation.replay` before returning an existing run; records `evaluation.started` before executing cases; creates the completed run record; then records `evaluation.completed`. The repository and audit sink are independent injected dependencies, and the inspected runner does not declare a shared transaction context or typed acknowledgement between them.

The tests assert successful run persistence and the final `evaluation.completed` event, plus idempotent replay and `evaluation.replay`. They do not establish behavior when the start audit fails, execution fails after start, persistence succeeds but completion audit fails, or the audit sink acknowledges ambiguously.

**Disposition:** Evaluation Run remains outside EC-07. D05 extension and D02 actor/scope/source/ack mapping remain required; evaluation assertions are not release-quality acceptance.

### 58.6 Workload Credential Exchange — post-issuance audit exception can misclassify an issued credential

Inspected:
- `src/group_foundation/cloud_run_workload_identity.py`
- `tests/test_cloud_run_workload_identity.py`

The exchange invokes the credential issuer, validates the returned credential, records `issued`, and returns the credential. The same broad `except Exception` catches an exception from that `issued` audit call and then attempts to record `denied` before re-raising. Therefore, if issuance succeeds but the `issued` audit append fails, the caller may receive an exception even though the credential side effect may already have occurred; the fallback `denied` record can misstate that outcome. This is source ordering, not proof that every issuer has a particular side effect.

The focused tests cover successful issuance/audit, replay denial, unknown/inactive registration and bounded lifetime. They do not inject an audit failure after issuer success or assert an issuance reconciliation/idempotency outcome.

**Disposition:** Workload Exchange remains a deferred EC-01 candidate. No runtime behavior change is authorized by this characterization; the existing governing issuance/reconciliation contract and Architecture/Security disposition must resolve semantics first.

### 58.7 Human and Agent matching — reservation precedes success audit

Inspected:
- `src/group_operating_systems/hr/matching.py`
- `src/group_operating_systems/workforce/agent_matching.py`
- `tests/test_human_talent_registry.py`
- `tests/test_agent_capability_registry.py`

Both verifier paths reserve capacity/task slot before recording a successful match audit. Failed reservation is also audited before the verifier raises its ineligible result. The focused tests exercise repository reservation concurrency/release and verifier success/authorization behavior, using local match-audit fakes. The reviewed verifier code does not declare a transaction context that joins the reservation operation and the audit call.

Accordingly, an audit exception after successful reservation is a possible source-side effect ambiguity; the inspected tests do not characterize it with a failing sink and do not prove an atomic reserve-plus-audit unit of work. The separate profile-service transaction contexts do not establish the verifier's reservation/audit transaction.

**Disposition:** Talent Match and Agent Capability Match remain UNCLASSIFIED / D05 DECISION REQUIRED. No EC-07 inclusion or Foundation event equivalence is inferred.

### 58.8 Consolidated evidence and remaining closure requirements

| Port | Source ordering / test evidence established | Material proof still absent |
|---|---|---|
| Task Output | Source mutation/read-queue and sink call inside transaction context; same connection among source repositories; submit/replay/review audit-failure rollback tests | Production sink composition, sink enlistment, typed receipt, Foundation event mapping, restart read-back |
| Task Creation | Task + contract + sink call in transaction context; failing fake rolls back task and contract | Production sink composition/enlistment and durable Foundation receipt |
| Task Handoff | Handoff create/save and sink call inside transaction context; same connection among source repositories | Complete audit-fault matrix, production sink enlistment, typed receipt/read-back |
| Operations Read | Several read/list/report audit calls inside transaction context; denial prevents read/audit in test | Durable read receipt, sink enlistment, audit-failure and restart evidence |
| Evaluation Run | Replay/start/completion ordering and successful/replay assertions | Start/completion failure matrix, shared transaction or approved protocol, durable receipt |
| Workload Exchange | Issuer then issued audit; broad exception may attempt denied after issued-audit failure | Post-issuance audit-fault test and approved issuance reconciliation semantics |
| Human / Agent Match | Reservation precedes success audit; repository reservation tests | Atomic reserve-plus-audit semantics and audit-fault characterization |

No code/test/schema/API/permission/event-class changes were made. No injected port is reclassified as a Foundation AuditEvent producer. No production composition, cross-stream bridge, durable receipt, restart reconciliation, or phase acceptance is inferred. D02 R1–R8 remain OPEN; EC-01–EC-12 remain PARTIAL / OPEN; AD-040 remains NOT ASSIGNED / NOT STARTED; W1 / Issue #521 remains OPEN / BLOCKING W2.


## 59. Remaining three injected audit ports — lifecycle and profile-service assertion review — 12 December 2026

This section completes the assertion-level pass for the three ports not expanded in §58. It is source/test characterization only.

### 59.1 Task Lifecycle / Task Transition

Inspected:
- `src/group_operating_systems/tasks/lifecycle_application.py`
- `tests/test_task_lifecycle_application_service.py`

The service checks that task and execution-contract repositories share a connection. It also checks the assignee verifier's exposed connection when one is available; that does not validate the audit sink's connection. A transition runs inside the injected transaction context, performs the required output/approval checks, may resolve or release assignee capacity, saves the task, then calls `record_task_transition`.

The focused test suite asserts trusted-context and Foundation denial, expected-version enforcement, evidence-backed review/completion gates, pending/final approval verification, assignment eligibility, and successful event actor/task-version fields. It also includes `test_audit_failure_rolls_back_lifecycle_transition`, which asserts that a failing fake sink leaves the task at its original Draft status/version.

The rollback assertion proves the task repository state rolls back in the test's SQLite composition. It does not prove that every assignee-verifier side effect is part of the same physical transaction, that an injected production audit sink is enlisted, or that a typed Foundation receipt is durable/readable after restart. In particular, assignment resolution and capacity release are delegated side effects; the exact transaction relationship depends on the concrete verifier composition, not solely on the task/contract connection check.

**Disposition:** Task Transition remains outside the approved EC-07 action boundary. No additional transition action or event class is inferred.

### 59.2 Human Talent Profile

Inspected:
- `src/group_operating_systems/hr/service.py`
- `tests/test_human_talent_registry.py`

Create, update, current-profile read and historical-version read each call `record_profile_event` within the service's injected transaction context, after the corresponding repository operation. The service receives a transaction-context factory and a repository, but does not verify that the injected audit sink shares the repository connection.

The focused tests assert profile read metadata and omission of competency details from the audit event; create/update/version preservation; and the exact action sequence `profile_created`, `profile_updated`, `profile_version_read`, `profile_read`. The denial test establishes that an unauthorized read is rejected. The reviewed tests do not inject audit failure for create/update/read/version-read and do not prove rollback, sink enlistment, typed receipt, durable Foundation mapping or restart read-back.

**Disposition:** TalentProfileAuditSink remains UNCLASSIFIED / D05 DECISION REQUIRED. D04 purpose/minimization review remains required. Human talent profile events are not equated with Agent Capability profile events.

### 59.3 Agent Capability Profile

Inspected:
- `src/group_operating_systems/workforce/agent_service.py`
- `tests/test_agent_capability_registry.py`

Create, update and current-profile read call `record_agent_profile_event` inside the injected transaction context after the repository operation. The service validates employee/principal binding and records a documented purpose. As with the human profile service, the source does not verify that the injected audit sink shares the repository connection.

The focused tests assert actor permission selection, read action metadata, and the exact create/update/read action sequence: `agent_capability_profile_created`, `agent_capability_profile_updated`, `agent_capability_profile_read`. They exercise unauthorized-read denial. The reviewed tests do not inject audit failure across these operations and do not establish sink enlistment, durable typed receipt, Foundation stream mapping or restart read-back.

**Disposition:** AgentCapabilityProfileAuditSink remains UNCLASSIFIED / D05 DECISION REQUIRED. D04 purpose/minimization review remains required. Agent capability data remains distinct from human talent data.

### 59.4 Completion of the eleven-port assertion pass

Sections §58–§59 now cover the eleven previously inventoried injected ports at source-order/test-assertion level. This closes an inventory task only; it does not close any W1 event-class or D02 requirement.

| Port | Focused audit-fault evidence | Current boundary |
|---|---|---|
| Task Creation | Failing fake rolls back task and contract | Outside EC-07; production sink UNKNOWN |
| Task Transition | Failing fake rolls back task state | Outside EC-07; delegated capacity side effects and production sink composition not fully proved |
| Task Output | Submit/review rollback; replay preserves prior output | Five exact D05 EC-07 actions only; sink durability/composition UNKNOWN |
| Handoff | Success and transition assertions; no complete audit-fault matrix established in reviewed tests | Outside EC-07 |
| Operations Read | Denial prevents read/audit; no sink-failure/restart proof | Outside EC-07 |
| Evaluation Run | Successful completion/replay assertions; no start/completion failure matrix | Outside EC-07 |
| Workload Exchange | Success/replay/registration tests; no post-issuance audit-failure probe | Deferred EC-01 candidate |
| Human Talent Profile | No injected audit-failure rollback test identified in reviewed file | UNCLASSIFIED / D05 decision required |
| Agent Capability Profile | No injected audit-failure rollback test identified in reviewed file | UNCLASSIFIED / D05 decision required |
| Human Talent Match | Reservation precedes success audit; no reserve-plus-audit fault test | UNCLASSIFIED / D05 decision required |
| Agent Capability Match | Slot reservation precedes success audit; no reserve-plus-audit fault test | UNCLASSIFIED / D05 decision required |

No code/test/schema/API/permission/event-class changes were made. No production sink, cross-stream bridge, typed durable receipt, restart reconciliation or W1 acceptance is inferred. D02 R1–R8 remain OPEN; EC-01–EC-12 remain PARTIAL / OPEN; AD-040 remains NOT ASSIGNED / NOT STARTED; W1 / Issue #521 remains OPEN / BLOCKING W2.


## 60. D02 SQLite adapter — current-branch source/test gap revalidation — 12 December 2026

Re-fetched the adapter, contract, focused tests and the governing SQLite conformance review from this branch. This is a current-branch revalidation of the previously recorded D02 findings, not a new semantic decision. No runtime or test code was changed and no tests were executed in this step.

### 60.1 Exact current source anchors

- `src/group_foundation/audit_adapters.py`, blob `0edd3b406f2d3957500d134bee7847644c6185cc`:
  - lines 223–233: caller-owned transaction append catches `sqlite3.Error` and returns UNKNOWN without a `transaction_ref`;
  - lines 254–258: staged identities are registered in the process-local map only after successful insert/compare;
  - lines 263–268: standalone `BEGIN IMMEDIATE` failure returns REJECTED without exact read-back;
  - lines 298–320: staged resolution requires the process-local transaction map before exact lookup;
  - lines 329–339: FOUND_CONFLICT is mapped to REJECTED; NOT_FOUND_COMPLETE is interpreted against the caller-supplied transaction outcome.
- `src/group_foundation/audit_contract.py`, blob `0576d4954340b96d5e15b2e4ba009988ff2a6a6d`: the receipt enum exposes only STAGED / COMMITTED / REJECTED / UNKNOWN; the exact lookup enum separately exposes FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN. The append receipt cannot itself preserve FOUND_CONFLICT as a distinct disposition.
- `tests/test_foundation_audit_adapters.py`, blob `f5352c1fc346fd90b974e9c9a292edd95b914718`: positive coverage includes idempotency, staged commit/rollback, unknown read-back retry, lost commit acknowledgement, forged transaction reference, exact lookup under a concurrent writer, standalone connection reopen and concurrent duplicate append.

### 60.2 Gap-by-gap assertion recheck

| D02 concern | Existing focused assertion | Missing assertion / behavior still open |
|---|---|---|
| R4 — begin/availability failure classification | Existing tests cover exact lookup UNKNOWN while another writer holds an uncommitted write; standalone event survival after reopen | No test forces standalone `BEGIN IMMEDIATE` to fail while the same identity already exists durably. Source returns REJECTED before exact lookup. |
| R5 — caller-owned append failure receipt | Existing tests cover successful STAGED append and later commit/rollback/lost-ack resolution | No test injects `_insert_or_compare` read/insert failure inside an active caller transaction and verifies that UNKNOWN remains resolvable with the owning transaction reference. Source currently omits that reference and staged registration. |
| R6 — restart recovery | Existing test reopens a connection and reads a standalone COMMITTED event | No test persists a STAGED receipt, recreates the adapter, then resolves it after the outer transaction outcome. Source currently requires process-local staged-map membership. |
| R7 — conflict preservation | Existing test verifies same-identity/different-content standalone append is rejected and exact read reports FOUND_CONFLICT | No test exercises staged resolution against FOUND_CONFLICT and requires the conflict to survive as a typed integrity result. Source collapses it to REJECTED. |
| R8 — transaction ownership / exact absence boundary | Existing UoW tests register adapter and registry on the same connection and pass the UoW transaction reference; forged/missing reference tests reject unregistered references | No proof that the string intrinsically binds to the actual transaction owner; no generic proof token for NOT_FOUND_COMPLETE. These require contract/composition semantics, not merely another happy-path assertion. |

The code-level findings remain consistent with the detailed conformance review already in this repository. The test suite's positive coverage is substantial; the missing rows above are specific boundary/fault assertions, not a claim that all adapter tests are inadequate.

### 60.3 Decision and execution boundary

The Owner-led Architecture/Security record accepts the five D02 semantic invariants for continued contract drafting and implementation planning only. It does not authorize generic Foundation runtime/API/schema implementation. The current SQLite review likewise requires D02 decisions on UNKNOWN versus REJECTED, caller-owned receipt recovery, restart resolution, conflict/quarantine signaling, transaction-owner binding and adapter-specific exact absence before a conformance claim.

Accordingly:
- No adapter behavior, receipt enum, protocol, schema, API, transaction identity, quarantine workflow or production wiring is changed here.
- No new fault tests are added while their expected semantics and result types remain undecided.
- The current source/test findings are evidence for the bounded Architecture/Security and Owner decision, not acceptance of D02.
- A future implementation increment must be separately authorized and must not infer cross-store atomicity or production durability from this SQLite reference adapter.

**Disposition unchanged:** D02 R1–R8 OPEN; EC-01–EC-12 PARTIAL / OPEN; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. AD-040 external reviewer appointment is waived as an internal delivery gate under DEC-GROUP-003; historical scope remains traceability material and no independent assurance claim is made. This does not waive W1 acceptance evidence.


## 61. DEC-GROUP-003 reconciliation — AD-040 is not an internal delivery gate — 12 December 2026

The current W1 inventory and assurance supplement are reconciled with the Owner-approved `DEC-GROUP-003` and `OWNER_LED_VALIDATION_AND_PRODUCTION_FEEDBACK_POLICY.md` (effective 6 December 2026).

### 61.1 Governing rule

For this private internal project:
- External assessment, a third-party assessor, independent human reviewer, separate assurance agent, and AD-040 reviewer appointment are **not prerequisites to internal W0–W7 progress**.
- The assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation.
- The Owner retains final acceptance and all reserved authority.
- No independent assurance, external certification or third-party approval claim may be made from the assistant's own review.

### 61.2 What is not waived

DEC-GROUP-003 does not waive technical controls or evidence. Exact-scope authorization, cross-company isolation, source provenance, complete-enumeration semantics, UNKNOWN/conflict handling, fault testing, durable recovery, technically independent failure domains, backup/restore, operational runbooks and actual production evidence remain required at their applicable gates. A technically independent recovery store or separate administrative failure domain is not an external assessor and is not waived.

### 61.3 Effect on this inventory

This section supersedes any current-status wording in §§50–60 that treats AD-040 reviewer assignment or an independent assurance report as a prerequisite to W1 internal progress or acceptance. Historical AD-040 handoff/scope documents remain traceability references only. The status “NOT ASSIGNED / NOT STARTED” describes the historical reviewer appointment; it is not a blocker under DEC-GROUP-003.

The substantive gates remain unchanged: D02 R1–R8 OPEN; EC-01–EC-12 PARTIAL / OPEN; production composition and technical independent durability NOT PROVEN; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. Owner-led internal verification and the Owner's formal W1 acceptance remain required. No runtime, schema, permission, provider, credential, key, retention, restore, deployment or production change is authorized by this clarification.


## 62. R1 source-event identity expression census — 77 direct Foundation producers — 12 December 2026

A bounded source pass re-opened the 21 files named by the 77-row D05 schedule against current main `298d551de3e6c2eb998dfac44131bd2e618e6170`. The pass inspected the `event_id` expression at each scheduled constructor. It is a static expression census, not a retry/restart execution test and not an identity-policy decision.

### 62.1 Expression classes observed

| Observed expression class | Rows | FND population | What is established |
|---|---:|---|---|
| Fresh UUID expression appears directly in the Foundation event-ID construction | **49** | FND-003–011, 013, 015, 028–033, 035–055, 057, 061–062, 066–073 | The event ID is minted at the event-construction boundary. The expression itself does not show a source-owned durable transition ID or persisted intent available before first append. |
| Event ID is derived from a domain record/resource identifier | **25** | FND-001–002, 012, 014, 016–027, 034, 056, 058–060, 074–077 | A source record/resource identifier is available to the constructor. The expression alone does not prove that the ID is persisted before append, survives rollback/retry, or is unique for every repeated transition on the same resource. |
| Event ID is derived from a source outbox identity | **3** | FND-063–065: FND-063 is a reconciliation outbox ID, FND-064 a provider-usage outbox ID, and FND-065 a persisted model-usage outbox ID. | The relay maps a source outbox event identity to a Foundation event ID. This is the strongest observed source-owned identity boundary in the bounded set; exact retry/restart conformance still depends on source outbox persistence and relay tests. |

**Count note (corrected in inventory §64):** the 28 non-UUID rows comprise 25 domain-record/resource-derived rows plus 3 source-outbox-derived rows. Totals: 49 + 25 + 3 = 77. The FND row ranges above are the D05 schedule identifiers, not additional constructor counts.

### 62.2 Source-specific observations

| Source file / D05 rows | Current event-ID construction pattern | R1 implication |
|---|---|---|
| `group_foundation/access_control.py` — FND-001–011 | Grant/revoke rows derive from grant IDs; authorization denial/allow rows use fresh UUID expressions. | Mutation IDs and access-attempt IDs have different identity sources; no common retry guarantee follows. |
| `group_foundation/permission_governance.py` — FND-012–017 | Create/grant/revoke derive from rule/permission/mapping IDs; rule/catalog transitions include fresh UUID expressions. | Transition IDs need a persisted transition identity, not only the resource ID or a new append-time UUID. |
| `group_foundation/approval_workflow.py` — FND-018–027 | Event IDs derive from artifact/request/evidence/approval IDs and action labels; artifact ID itself is allocated with UUID before the write path. | Source-record identity is present, but persistence/idempotency across a rolled-back/retried operation and repeated same-action transitions must be proven. |
| `group_foundation/scoped_access.py` — FND-028–031 | Denial, allowed, grant and revoke events use fresh UUID expressions. | No durable authorization-attempt/transition identity is visible in the constructor expression. |
| `group_foundation/request_boundary.py` — FND-032–033 | Audit event ID uses fresh UUID; request correlation ID is separately generated/supplied. | Correlation is not event identity; a repeated boundary attempt can mint a different event ID. |
| `group_foundation/workforce_identity.py` — FND-034–035 | Grant revocation derives from grant ID; principal-identity transition uses fresh UUID. | The two transition types have distinct identity provenance. |
| `group_foundation/application.py` — FND-036–054 | Authentication/session/external-identity and Owner registry helper events use fresh UUID expressions; several are constructed inline around repository calls. | The source does not expose a common persisted semantic-transition identity for these rows. Retry/restart identity reuse is not established. |
| `group_foundation/governance.py` — FND-055 | Shared helper creates `audit:{uuid4().hex}` for all four exact caller/action sub-dispositions. | Helper call identity is fresh per invocation; caller transition identity is not passed into the helper. |
| `group_foundation/evidence.py` — FND-056–057 | Evidence registration derives from `evidence_id`; integrity check uses fresh UUID. | Registration identity follows the evidence record; each integrity check has no visible persisted check/transition ID. |
| `group_foundation/sod_policy_registry.py` — FND-058–059 | IDs derive from policy ID and version. | Versioned resource identity is available; repeated action/version uniqueness and pre-append persistence still require proof. |
| `group_foundation/registry_service.py` — FND-060 | ID derives from resource type and resource ID. | Resource identity is available; whether every create retry reuses the same resource ID is a source/application idempotency question. |
| `tia/agents/audit_sink.py` — FND-061 | ToolBroker Foundation sink creates `tia-audit:{uuid4()}`; attempt ID is separate metadata. | Attempt metadata is not stable event identity; repeated sink invocation can mint a new event ID. |
| `tia/application.py` — FND-062 | Shared `TIAApplication._audit` helper creates `tia-audit:{uuid4().hex}`; 26 helper call expressions feed it. | Source transition identity is not supplied to the helper. A repeated helper call can mint a new event ID; the existing source review does not prove retry/restart reuse. |
| `tia/agents/reconciliation_outbox.py` — FND-063–064 | Foundation event ID is derived from persisted outbox `event_id`. | Source-owned outbox identity is carried into the relay; this is a candidate conforming pattern, subject to exact source outbox persistence/ack/restart evidence. |
| `tia/agents/model_usage_audit.py` — FND-065 | Foundation event ID equals persisted `item.outbox_id`. | Source-owned outbox identity is directly reused; existing tests cover commit/lost-response/reopen behavior, but do not generalize to other producers. |
| `group_operating_systems/catalog/approval_application.py` — FND-066–069 | Foundation audit IDs use fresh UUID expressions; the separate catalog event log also allocates its own event IDs. | The catalog event log ID and Foundation audit ID are separate; no bridge or shared identity is inferred. |
| `group_operating_systems/strategy/venture_task_binding_application.py` — FND-070–073 | Proposal/review/read/list Foundation audit IDs use fresh UUID expressions; proposal/review records have separate IDs. | Record IDs are not passed as Foundation event IDs in these constructors; retry identity reuse is unproved. |
| `group_operating_systems/strategy/company_provisioning.py` — FND-074 | Foundation event ID derives from `record.provisioning_id`; provisioning ID is allocated before save/audit. | A source record ID exists, but whether a retried provisioning request reuses the same ID across rollback/restart requires source idempotency proof. |
| `group_operating_systems/workforce/company_factory_fit_service.py` — FND-075 | Event ID derives from `assessment_id`. | Assessment identity is available; retry/restart persistence and one-event-per-semantic-transition need proof. |
| `group_operating_systems/strategy/company_factory_owner_decision.py` — FND-076 | Event ID derives from `decision_id`. | Decision identity is available; creation retry behavior and transaction boundary require proof. |
| `group_operating_systems/strategy/company_factory_workforce_preparation.py` — FND-077 | Event ID derives from `preparation_id`. | Preparation identity is available; creation retry behavior and transaction boundary require proof. |

### 62.3 R1 conclusion and safe next work

1. The 49 append-construction UUID expressions are **R1 candidates requiring source-specific review**; they are not automatically proof of a defect because a producer may construct an event once and preserve it across a bounded operation. The current source expressions do not themselves demonstrate durable pre-append identity reuse across retries/restarts.
2. The 26 domain-record-derived rows are not automatically conformant. A resource ID is not necessarily a semantic transition ID; repeated transitions/read events on one resource may require distinct identities, while retries of one transition must reuse the same identity.
3. The two source-outbox-derived rows are the strongest bounded identity patterns. Their evidence must not be generalized to the other 75 rows or to the 11 injected ports.
4. The next safe R1 task is to trace each candidate from request/idempotency key or source transition creation through persistence, append, retry and restart, prioritizing append-time UUID helpers and repeated-transition resource-derived IDs. Add no identity algorithm, preimage, event schema or producer migration until D05/D02 disposition the source-specific contract.

**Disposition:** R1 remains OPEN; R8 remains a bounded census rather than an exhaustive reachable-producer/stream map; D02 remains NOT CROSS-DOMAIN ACCEPTED; EC-01–EC-12 remain PARTIAL / OPEN; W1 / Issue #521 remains OPEN / BLOCKING W2. This section makes no runtime/test change and does not authorize the separately reserved implementation increment A.


## PostgreSQL Foundation audit participant vs D02 append contract — inventory §63

### Scope and source identity
- Re-fetched `src/group_foundation/postgres_audit_store.py` at the current PR branch. Blob SHA: `32a75f4b1c9467d7d04ca03707f295b4a39322ff`.
- This class is explicitly a caller-managed Foundation audit-event transaction participant, not a D02 `FoundationAuditAppendPort` adapter, acknowledgement/read-back protocol or independent witness.
- Its schema intentionally preserves legacy `AuditEvent` semantics: nullable `event_id` and nullable `correlation_id`; unique index on non-null event IDs. It does not persist the D02 source-namespaced identity tuple or canonical V1 immutable envelope.
- `append_audit(event) -> None` performs INSERT on the supplied psycopg connection and never commits/rolls back. A PostgreSQL unique violation (SQLSTATE 23505) is translated to `DuplicateRecordError`; other errors propagate. This is not a typed COMMITTED/REJECTED/UNKNOWN receipt and does not distinguish exact-content replay from same-ID/different-content conflict.
- `list_audit_events` filters by correlation/resource type/resource ID and orders rows; it has no exact event-ID lookup result, completeness token, cursor/snapshot contract or D02 `read_exact` implementation.

### Existing PostgreSQL proof and its limits
- Re-fetched `tests/test_foundation_postgres_audit_store.py`, blob SHA `12a98f889180e4e90959b3b22fd3aa402dc29bac`.
- Existing tests prove schema baseline/idempotency, nullable legacy identity behavior, duplicate non-null ID translation, same-connection Unit-of-Work commit/rollback with another participant, and nested transaction behavior that leaves final outcome with the outer caller.
- These tests provide useful same-connection transaction-participation evidence. They do not establish D02 transaction_ref owner authentication, staged receipt recovery, exact identity/content read-back, conflict-preserving lookup, authoritative NOT_FOUND_COMPLETE, or restart reconciliation.
- Constructor schema migration applies only on an idle connection and verifies when already in a transaction; the exposed `connection` property allows exact connection identity checks. Neither fact creates a durable transaction identifier or an authenticated transaction-owner binding.

### Cross-adapter reconciliation
| D02 question | SQLite reference adapter | PostgreSQL audit participant inspected |
|---|---|---|
| Typed append receipt / source-namespaced immutable identity | Present as a separate reference adapter, with the §60 gaps | Not implemented by this participant; legacy `AuditEvent` + `None` return |
| Caller-owned transaction | String `transaction_ref` convention; owner binding unresolved | Joins caller's psycopg connection/UoW; no D02 transaction_ref or receipt |
| Exact read-back | `read_exact` exists; completeness proof is adapter-bounded | No exact-ID read API; list filters are not an equivalent proof |
| Begin/commit ambiguity | §60 records unresolved classification/reconciliation gaps | Not represented as a typed result; database exceptions propagate, caller/UoW owns outcome |
| Staged restart recovery | Process-local map prevents recovery after adapter restart | No staged receipt mechanism exists to recover |
| Same-identity/different-content conflict | Exact lookup distinguishes conflict, but staged resolution currently collapses it to REJECTED | Unique constraint surfaces duplicate ID only; no immutable-content comparison or typed conflict result |

### Disposition
- PostgreSQL transaction-participant tests must not be cited as PostgreSQL D02 append-contract conformance. They prove a narrower same-connection atomicity property for the legacy Foundation audit store.
- No evidence supports declaring PostgreSQL equivalent to SQLite's D02 adapter, nor does the absence of a D02 PostgreSQL adapter prove a production deployment gap by itself; runtime composition remains a separate evidence question.
- Safe next work: keep the legacy participant and D02 reference adapter explicitly separated in the inventory; identify any approved PostgreSQL D02 adapter/composition only if one is introduced through an authorized architecture decision.
- Blocked work: no conversion of this participant to V1 envelopes, no receipt/API/schema changes, no event-ID migration, no new conflict/absence semantics and no production composition.
- R1–R8 remain OPEN; D02 remains NOT CROSS-DOMAIN ACCEPTED; EC-01–EC-12 remain PARTIAL / OPEN; W1/#521 remains OPEN / BLOCKING W2.
- Documentation-only source/test characterization. No runtime/test code changed and no tests were run for this section.


## R1 census arithmetic correction — inventory §64
- Reconciled §62.1's class counts against its own D05 row populations and §62.2 source-specific observations.
- The prior count note incorrectly said the 28 non-UUID rows comprised 26 domain-derived + 2 outbox-derived rows. The supported split is **25 domain-derived + 3 source-outbox-derived** (FND-063 reconciliation, FND-064 provider usage, FND-065 model usage).
- The headline totals remain unchanged and reconcile: **49 UUID-expression + 25 domain-derived + 3 outbox-derived = 77** direct Foundation producer constructors. The source-specific table already describes all three outbox-derived rows; the error was confined to the explanatory count note.
- Corrected the note in §62.1 and recorded this reconciliation to prevent the earlier contradictory 26+2 split from being reused.
- This is a documentation arithmetic correction only. No source classification, runtime/test behavior, identity policy or W1 disposition changed. R1 remains OPEN; W1/#521 remains OPEN / BLOCKING W2.



## R1 UUID candidate call-path trace — Foundation authentication and authorization slice — inventory §65

### Inspected branch sources
- src/group_foundation/application.py, blob 222590f30a1e7f61f5344c4ec3842dd8cc656ad2.
- src/group_foundation/access_control.py, blob 67bdb1cce24642e6f7e2071e45376afb3b902f13.
- src/group_foundation/scoped_access.py, blob 65e91f792ca0666064f9faedc876c2edf404b035.
- src/group_foundation/request_boundary.py, blob c2849cd7aa149527340b4f8b699201f785835a39.
- tests/test_request_boundary.py, blob 772629dd87de4ca748a4ee85f941dd110154cfe0.

### Findings by semantic operation
| Source path | UUID-backed event operation | Source/transaction facts | R1 interpretation |
|---|---|---|---|
| FoundationApplication.authenticate | Verification failure, workforce-identity denial and successful authentication | Failure events are appended through _append_audit_in_transaction; successful session creation and success event share one repository transaction. Method accepts credential only; no explicit transition/idempotency key is passed to the event constructor. | Success event follows a session ID that exists before append, but event ID is still freshly generated. Failure IDs are per invocation. Neither case proves retry-stable semantic identity. |
| FoundationApplication.authenticate_virtual_agent | Workload credential failure, principal denial, assignment denial and success | Failure branches append audit through the transaction helper; success path persists workload replay/session-side state and appends audit in a repository transaction (source around lines 210–290). | Attempt/result identity is minted at audit construction. Credential replay identity and audit event identity are separate concepts; no stable audit-transition key is passed. |
| FoundationApplication session lifecycle | Boundary-validation revoke, self/admin revoke, inventory read, bulk employee revoke | Self/admin and bulk revoke mutations are performed in a repository transaction with audit. Inventory list is obtained before its audit transaction. Bulk path creates one fresh UUID event per revoked session. | Session ID identifies the affected resource, not necessarily the individual revocation transition. Bulk emits multiple independently minted event IDs. Inventory is a read occurrence, not a mutation. |
| FoundationApplication external identity | Bind, state change, and one revoke event per session revoked during deactivation | Bind and state/session revocations are within repository transactions; the binding state event follows the per-session revocation events. | Principal/binding IDs identify resources, while each state/revocation event gets a new UUID. One state change can emit multiple events; a single resource ID cannot stand in for all transition identities. |
| FoundationApplication evidence helper | _audit_evidence_action event for an evidence action | Fresh UUID is created in the helper; helper receives action, evidence ID and outcome but no caller-supplied transition ID. | Evidence ID identifies the evidence object; repeated actions on that object need distinct occurrence identities, while retries of one action would need a separately defined stable intent key. |
| FoundationApplication audit-history read | Owner audit-history access event | Fresh UUID; the event records the access attempt and is appended before history is returned. | Read occurrence identity is distinct from the returned history snapshot/completeness. No snapshot/cursor proof is implied. |
| AccessController.require | Denial reasons (missing scope/catalogue/employee/assignment/role/grant/Owner approval) and allowed authorization result | Each denial/allowed branch constructs a fresh UUID event. Allowed event is appended in a repository transaction; denial helper has a distinct error/logging policy. | These are authorization-decision occurrences, not mutations to the target business resource. Repeated checks may be distinct attempts; request correlation alone would not be an idempotency key. |
| ScopedAccessController.require_scope | Scope-denial and allowed decision events | Every denial branch calls _audit_scope_denial which creates a fresh UUID; allowed path also creates a fresh UUID. | Multiple denial causes map to one helper but each invocation is a new event occurrence. No caller transition ID is supplied in this API. |
| Scoped grant/revoke | Grant creation and revocation events | Grant mutation and append are in one repository transaction. grant_id is available in the operation and reason, but event_id is independently generated with UUID. | This is a higher-priority mutation candidate: a durable grant ID exists, but the event's semantic transition identity is not derived from it. Whether grant_id + action is sufficient or whether a separate transition ID is required remains a D05/D02 contract question. |
| RequestAuthenticationGuard | Missing-credential and post-authentication boundary-denial events | Guard creates/accepts a correlation ID and binds it with correlation_context; event IDs are independently generated UUIDs. Focused tests assert correlation ID is carried on events and that credentials are not recorded. | Correlation binds request context but is not event identity. Repeating an operation with the same caller-supplied correlation ID can still construct a new event ID; tests do not establish idempotent event identity reuse. |

### Focused test evidence and gaps
- tests/test_request_boundary.py contains named cases test_correlation_id_is_validated_and_bound_for_request_scope, test_missing_credential_is_audited_with_request_correlation, test_malformed_provider_claims_are_audited_as_authentication_failure, test_context_is_revalidated_before_binding, and append-failure cases for missing-credential and verifier-failure paths. They prove request correlation and selected append-failure behavior, not event-ID reuse across repeated request attempts or process restart.
- Existing source comments explicitly describe session creation + success audit as one durable operation in the repository transaction; this is a narrower same-repository atomicity statement, not D02 typed append receipt or cross-store/production composition proof.
- The source pass did not execute tests. Test file names guessed during initial lookup were not present at the attempted paths; no test result is claimed for this section.

### Safe prioritization / disposition
1. Highest-priority follow-up is the mutation family where a stable domain identifier already exists but the event uses UUID: scoped grant create/revoke, session revoke, external identity bind/state, and evidence actions. Trace whether caller retry can recreate the same mutation and whether the source record/transition intent is persisted before append.
2. Treat authentication/authorization denials and allowed checks as attempt/decision events, not automatically as idempotent mutations. The contract must say whether transport retry is the same logical attempt or a new security observation; correlation ID alone cannot answer that.
3. Keep read events (session inventory and audit-history access) separate from state transitions and from any claim of complete/snapshot-consistent read evidence.
4. No event ID algorithm, deterministic preimage, correlation-to-identity mapping, schema, producer migration or expected-result test was introduced. Those require the source-specific D05/D02 semantic disposition.

**Disposition:** This closes only a bounded call-path characterization slice of the 49 UUID-expression candidates. It does not close R1 or R8, does not promote any producer to CONFORMANT, and does not establish production composition. D02 R1–R8 remain OPEN; EC-01–EC-12 remain PARTIAL / OPEN; W1/#521 remains OPEN / BLOCKING W2. Documentation-only; no runtime/test code changed and no tests were run.



## Scoped grant UUID candidates — existing atomicity tests and identity gap refinement — inventory §66

### Source/test revalidation
- Current branch source: src/group_foundation/scoped_access.py, blob 65e91f792ca0666064f9faedc876c2edf404b035. Both grant_scoped_permission and revoke_scoped_permission enter repository.transaction(); each mutates the scoped grant and appends its Foundation AuditEvent inside that transaction. event_id remains independently generated from uuid4; grant_id is present as source identity and is included in the reason, not used as the event ID.
- Current branch test: tests/test_scoped_access_control.py, blob 52aece8261fb99987c4311f58c9670e13f14dfd5.
- Four exact SQLite fault tests exist:
  1. test_sqlite_scoped_grant_audit_rejection_rolls_back_grant
  2. test_sqlite_scoped_grant_append_then_error_rolls_back_grant_and_audit
  3. test_sqlite_scoped_revoke_audit_rejection_rolls_back_revocation
  4. test_sqlite_scoped_revoke_append_then_error_rolls_back_revocation_and_audit
- Each closes and reopens the SQLite repository to assert durable state. Grant rejection/append-then-error leaves no grant and no audit row; revoke rejection/append-then-error preserves the active grant and leaves no audit row.

### Corrected interpretation of the historical EC-02 note
- W1_EC02_SCOPED_GRANT_REVOKE_AUDIT_FAILURE_RECONCILIATION_2026-12-10.md records the earlier pre-fix state and, in its later implementation follow-up, explicitly says PR #1386 merged as d2bcf026793a284dd9d7dd795edb2169a90d8dd3 and enclosed scoped grant/revoke plus audit append in repository.transaction().
- Therefore the earlier paragraphs in that note describing mutation-before-audit without a transaction are historical baseline, not current-branch behavior. The four current tests provide SQLite reference-adapter evidence for rollback on append rejection and on an exception injected after append but before transaction exit.
- The injected append-then-error test is not a real lost COMMIT acknowledgement: the exception occurs inside the still-open Unit-of-Work and the outer transaction rolls back. Do not claim it proves resolution of an actually committed transaction whose acknowledgement was lost.

### Remaining R1/D02 identity question
- Transactional rollback closes the previously described local mutation-plus-audit atomicity gap for this scoped-grant path on the tested SQLite repository.
- It does not make the generated event ID stable across a caller retry after a completed successful operation, does not return a typed append receipt, and does not provide exact event-ID read-back/restart reconciliation.
- grant_id is caller-supplied and persisted as the scoped-grant primary identity. It can distinguish the grant resource, but grant creation and revocation are different semantic transitions; simply using grant_id as both event IDs would collide or conflate lifecycle events. Whether a transition-specific durable operation ID is required, and how the caller reuses it after an ambiguous outcome, remains a D05/D02 contract question.
- No behavior change, deterministic ID scheme, retry policy or new test expectation was introduced. The source/test review is documentation-only; tests were inspected but not executed in this pass.

**Disposition:** Scoped-grant state+audit transaction participation is evidenced for the SQLite reference adapter; R1 identity reuse and D02 receipt/read-back/restart semantics remain OPEN. No producer row is promoted to CONFORMANT; W1/#521 remains OPEN / BLOCKING W2.



## TIAApplication UUID audit call-site semantic classification — inventory §67

### Exact source reviewed
- src/tia/application.py, current branch blob re-fetched during this pass. _audit constructs event_id=f"tia-audit:{uuid4().hex}" on every helper invocation; no caller parameter exists for a source transition ID or operation/idempotency key.
- The helper appends the legacy Foundation AuditEvent to foundation.repository. The inspected TIA test fixture uses a Foundation in-memory repository and a separate TIA SQLite connection; lexical Foundation transaction blocks do not establish one physical transaction across both stores (see §55).
- tests/test_tia_application.py currently contains three test methods. The positive assertion covers trade-request create/read action presence; the other two cover forged-context rejection and cross-Business read denial. It does not assert event identity behavior, all 26 helper call expressions, retry/restart semantics, or audit failure across each operation.

### Semantic groups and retry implications
| TIA operation family | Source identity available before/at audit | Ordering/transaction observation | Identity conclusion |
|---|---|---|---|
| Trade request create/transition | request_id; transition also has expected_version and occurred_at | TIA write then Foundation audit inside Foundation repository transaction; separate TIA connection in inspected fixture | request_id identifies resource; expected_version/target may describe a transition but no persisted operation key is passed to audit. Same request can have multiple legitimate transitions. |
| Counterparty create/read and evidence add/list | counterparty_id or evidence_id | Create/add are wrapped in Foundation transaction; reads/list complete before audit | Object ID is not an occurrence ID. Repeated reads are distinct access occurrences; retry semantics differ from create/add. |
| Discovery run/candidate decision | request_id, candidate_id; accepted candidate creates deterministic CP- prefixed candidate ID | Discovery run and candidate status/counterparty writes execute under Foundation transaction context, but TIA store is physically separate in fixture. Candidate decision uses expected DISCOVERED status and returns early for already accepted/rejected states. | Candidate status supplies some idempotent outcome behavior, not stable audit event identity. Accept emits two audit rows (counterparty create + candidate decision); each helper call mints a separate UUID. |
| Website inspection | counterparty_id and each returned evidence_id | Inspection service executes, then one audit per evidence record in a loop plus one inspection event, inside Foundation transaction context | One invocation can emit variable number of event IDs. Retrying may repeat inspection/evidence work; no operation ID or stable event identity is passed. |
| Verification record/list | check_id returned by record; counterparty_id for list | Record mutation and audit within Foundation transaction context; list read completes before audit | check_id identifies the created check, not an explicit retry key; list is a read occurrence. |
| RFQ create/read/submit | rfq_id; deterministic approval_id APR-RFQ-{rfq_id} | Create is wrapped in Foundation transaction context. Submit creates/submits Foundation approval request before later RFQ save + audit transaction. Already-ready RFQ returns early. | approval_id is a deterministic linked resource key, not a D02 audit receipt or source operation identity. Split ordering means approval creation/submission and RFQ save/audit are not proven atomic. |
| Offer receive/list | offer_id | Receive + audit in Foundation transaction context; list completes before audit | offer_id is resource identity; repeated receive/replay semantics depend on intake repository, not event_id. Read occurrence remains distinct. |
| Commercial analysis / risk review / operational assessment / report | analysis_id, review_id, assessment_id, report_id returned by service | Service result creation and audit are wrapped in Foundation transaction context. Operational assessment selects reuse vs run action from result.reused. | Returned record IDs identify results. Operational reuse is a distinct semantic outcome; event UUID is freshly minted for both run/reuse and no caller operation key is supplied. |
| Research/D03 reads | request/project/link IDs plus caller correlation_id | D03 calls are delegated through separate read port; these methods do not call TIA _audit directly in inspected source | Do not count delegated D03 read audit as a TIA _audit event or infer D03 audit completeness from TIA helper inventory. |

### Material distinctions
- The 26 helper expressions are syntactic call sites, not 26 unique event classes or guaranteed one event per request. Website inspection emits inside a loop; discovery acceptance emits two events; operational assessment chooses one of two actions at one call site.
- Resource IDs, deterministic linked IDs, expected versions and correlation IDs are useful source context but none is presently supplied to _audit as a durable transition identity. The helper itself always mints a new UUID.
- Foundation transaction participation is only one side of the fixture composition; TIA domain writes use a separate SQLite connection. No atomic cross-store claim is supported.
- The RFQ submit flow is particularly important: approval request creation/submission occurs before RFQ lifecycle save/audit. Existing deterministic approval ID supports lookup/reconciliation of the linked approval resource, but does not prove a single atomic transition or audit identity reuse.
- Reads (get/list) should be treated as access occurrences, not mutations. They happen after the read result is assembled and therefore do not prove snapshot-consistent read evidence or complete-history semantics.

### Safe follow-up priority
1. RFQ submit: trace idempotent replay across approval request state, RFQ version/status and audit append failure. Keep as a composition/ordering gap; no redesign authorized.
2. Discovery candidate acceptance: verify durable retry behavior across counterparty creation, candidate status transition and the two distinct audit events.
3. Website inspection: characterize whether evidence IDs are deterministic across adapter retries and whether a repeated inspection can create duplicate evidence; do not collapse per-evidence and inspection-level events.
4. Trade request transition and verification record: establish whether callers have a durable operation ID distinct from resource ID/version.
5. Offer intake, analysis, risk, assessment and report: trace each service's own idempotency/replay contract before selecting audit transition identity.
6. Keep list/read events outside mutation-idempotency assumptions.

**Disposition:** §67 narrows the 26-call TIA helper population into source-semantic groups and identifies concrete retry/composition questions. It does not establish stable transition identity, cross-store atomicity, production composition or D02 conformance. No runtime/test code changed and no tests were run in this documentation pass. R1/R3/R8 remain OPEN; D02 R1–R8 remain OPEN; EC-01–EC-12 remain PARTIAL / OPEN; W1/#521 remains OPEN / BLOCKING W2.



## Discovery and website evidence idempotency split — inventory §68

### Discovery candidate creation
- Source: src/tia/discovery/ingestion.py (blob 134e9ea464ab13abbac27028f83f86c1f986b171); src/tia/discovery/sqlite_repository.py (blob ed66b442759aeb0c01d02222e0b0ed8fbdfeabf5).
- Direct DiscoveryIngestionService.run mints DCR-{uuid4} for every seed before repository insertion. SQLite repository uniqueness is based on Business + request + normalized company name + normalized country, not candidate_id. A duplicate natural identity is detected and returns False; the newly minted candidate ID is not persisted.
- tests/test_tia_discovery.py (blob 37aa7be104606f5b874cb148a890048f7231950f) explicitly includes test_retry_suppresses_exact_duplicate_candidates, country case/spacing normalization and Unicode name normalization. This proves duplicate candidate suppression by natural key in the SQLite reference repository, not stable candidate_id reuse across runs.
- Governed provider path differs: tests/test_tia_governed_provider_integration.py (blob 7fcd5bdb66e2d9366b8f641eb86ff4cd227352d3) uses a task idempotency key at the provider boundary and asserts repeated invocation returns idempotent replay without a second provider call. This limits duplicate provider work for that governed path; it does not turn the direct service's random candidate ID into a durable transition ID.
- Thus discovery has bounded replay protection at two distinct layers: provider task idempotency in governed integration, and natural-key duplicate suppression in the local candidate repository. Neither should be overstated as D02 typed audit receipt or source-event identity conformance.

### Website inspection evidence identity
- Source: src/tia/website_intelligence/inspection.py (blob 24ed3fd88954292f1f6c50b50c0d705aabc897f3); evidence repository src/tia/evidence/sqlite_repository.py (blob 95e019a726b2fe4e640554355592a24201d93cdd).
- Governed inspect_with_provider constructs evidence_id_namespace from task.idempotency_key + provider_id + contract_version + counterparty_id + website_url. Each evidence ID is deterministically derived from that namespace, claim_key, final_url and inspected_at. If the evidence ID already exists, the service reads it back and requires exact item equality; mismatch raises WebsiteInspectionError.
- Direct inspect(adapter) has no namespace by default and uses a fresh uuid4 for each evidence fact. It can accept an explicit evidence_id_namespace, but the inspected TIAApplication.inspect_counterparty_website_as call passes no namespace. Therefore the ordinary TIA facade path is not shown to reuse evidence identity across retries.
- SQLite evidence table has evidence_id primary key. Exact read-back in the governed idempotent path is a local evidence identity/content check; it is not a Foundation D02 audit read-back receipt and does not prove cross-store atomicity.
- TIAApplication also emits one audit event per evidence record and a separate website-inspection event. The audit helper independently mints fresh UUIDs on every call; stable evidence IDs do not automatically make those Foundation event IDs stable.

### Test and proof boundaries
- The discovery test suite has explicit natural-key duplicate suppression assertions; governed provider integration tests assert provider idempotency replay and one provider call. The end-to-end TIA test also asserts one candidate persisted for the tested request.
- The source/test search identified the governed website provider integration path, but this pass did not execute tests and did not inspect every website-specific test assertion. No broader claim is made.
- No code changes, no new test expectations and no test execution in this documentation pass.

### Disposition
- Discovery candidate natural-key suppression is evidenced; stable candidate_id reuse is not.
- Governed website evidence identity is deterministic and exact-content checked; the direct TIA facade inspection path does not pass the namespace and remains fresh-UUID based.
- Provider task idempotency, domain candidate/evidence identity and Foundation audit event identity are separate layers. Evidence of one layer must not be used to close another.
- This narrows the R1/R3 follow-up for TIA discovery and website inspection but does not close either requirement, establish production composition, or promote EC rows. D02 R1–R8 remain OPEN; EC-01–EC-12 PARTIAL / OPEN; W1/#521 OPEN / BLOCKING W2.



## RFQ approval, offer intake, commercial analysis and risk review — inventory §69

### RFQ approval sequence and evidence boundary
- Re-fetched src/tia/application.py at the current PR branch. submit_rfq_for_approval_as authorizes tia.rfq.submit, loads the draft, returns early when already READY_FOR_APPROVAL with an approval_request_id, and otherwise derives deterministic approval_id APR-RFQ-{rfq_id}.
- If the Foundation approval resource is absent, the method creates and submits it before the RFQ lifecycle transition and before entering the later Foundation repository transaction that saves the RFQ and calls _audit. If the approval resource exists, the method validates action, Business scope key, requester and preparer; DRAFT is submitted, REJECTED/WITHDRAWN is rejected, other existing states proceed to local transition subject to lifecycle validation.
- This confirms the known split-progress boundary: Foundation approval state may advance before RFQ save/audit. The deterministic approval ID supports lookup of the linked approval resource; it is not a typed audit receipt or a transaction spanning Foundation and the TIA RFQ repository.
- tests/test_tia_phase5_application.py contains a same-call repeat assertion: second call returns the already-ready RFQ. As recorded in the prior EC-08 delta, the test does not assert exact audit-event delta before/after the repeat and does not inject approval success followed by RFQ save/audit failure. tests/test_tia_rfq_drafting.py proves RFQ repository optimistic versioning and stale-write rejection, not cross-store recovery.
- No external dispatch is evidenced: tia.rfq.dispatch is the Foundation approval action identifier. It is not evidence of sending an RFQ to a supplier.

### Offer intake
- Source: src/tia/offers/intake.py (blob b54dea35b4030a1666283be13faddd1d4648e10d); src/tia/offers/sqlite_repository.py (blob 4d929e97986456f4fc47df42ecf4d57c712b7574); tests/test_tia_offer_intake.py (blob 134f7d6f7437efde590a2e9239b57f06cc43a0c2).
- Intake validates exact request scope, counterparty existence and each source evidence's exact scope/counterparty binding before create.
- SQLite offer identity is offer_id primary key plus a natural uniqueness constraint on Business/request/counterparty/source_reference. The repository maps any SQLite integrity failure to OfferAlreadyExists(item.offer_id); it does not read back the natural-key duplicate to prove the stored offer matches the incoming content.
- Focused tests prove successful persistence, exact-scope/evidence validation, natural source-reference duplicate rejection and Business-scoped listing. They do not prove retry of the same offer_id after ambiguous create, exact duplicate-content equality, commit-ack loss, adapter restart recovery, or Foundation audit failure reconciliation.
- TIAApplication.receive_offer_as wraps offer_intake.receive and Foundation _audit in a Foundation repository transaction. The inspected TIA fixture stores TIA offer rows on a separate SQLite connection from the Foundation audit repository (see §55), so this lexical transaction does not establish atomic offer-plus-audit persistence. If Foundation append fails after the offer row has committed on its own connection, local TIA offer presence must be characterized independently; no test here proves a coordinated rollback.

### Commercial analysis and risk review
- Sources: src/tia/analysis/service.py (blob df611a3b46c5881d2cdb8158b2e66700122de879); src/tia/analysis/repository.py (blob 00d832ca8faec38b4c7d5307684e06f03c5fe785); src/tia/analysis/risk.py (blob 29dd2576605c7b65186c20c9ef270dfc0f1d0034); src/tia/analysis/risk_repository.py (blob 9b8355768f45cdf93bad641c19513e3a0fe57d53).
- CommercialAnalysisService validates that each scenario offer exactly matches the stored offer snapshot, calculates results and snapshots inputs, then creates analysis_id using fresh ANL-{uuid4}. SQLite repository uniqueness is only analysis_id. It rejects a duplicate ID but has no operation key or natural uniqueness rule for the same scenario set/time/analyst.
- RiskReviewService validates the offer and evidence linkage, then creates fresh RISK-{uuid4}. SQLite repository uniqueness is only review_id; multiple reviews for the same offer are validly listable and ordered by reviewed_at/review_id. Duplicate review_id is rejected, but the service does not accept a caller-owned review/transition ID.
- tests/test_tia_commercial_analysis_records.py proves immutable input snapshot persistence, incomplete-vs-ranked calculation behavior and scope checks. tests/test_tia_analysis_risk_conformance.py proves duplicate exact record IDs are rejected, deterministic history ordering, Business isolation and caller-owned SQLite transaction participation/rollback for the two TIA repositories. tests/test_tia_risk_review.py proves evidence-bound manual review persistence and validation.
- These tests establish local TIA repository behavior, not stable analysis/review identity across caller retries, Foundation audit receipt, or cross-store atomicity. In the inspected TIAApplication fixture, the analysis/risk repositories share the TIA connection with each other, while Foundation audit uses a separate repository/connection. The outer Foundation transaction therefore cannot be treated as a physical transaction encompassing those TIA records.

### Cross-cutting conclusions and next proof
- RFQ uses a deterministic linked approval resource ID but has a split ordering boundary; offer uses caller-supplied offer_id plus natural-key uniqueness; analysis and risk use fresh service-generated UUID-based record IDs. These are different identity contracts and must not be flattened into one idempotency rule.
- The Foundation audit helper independently generates a fresh event UUID for each successful helper invocation. None of these domain IDs is currently supplied to that helper as a stable source-transition event ID.
- The next decisive tests, once D02 semantics and composition are authorized, are: (a) RFQ approval-submitted then RFQ save/audit failure with both stores inspected after reopen; (b) offer duplicate natural key with same and conflicting content plus audit append failure; (c) analysis/risk append failure and replay after service completion; (d) exact event identity and read-back under retry/lost acknowledgement. Do not add tests with guessed expected semantics before that disposition.
- No runtime/test/schema/API/permission/event-class changes; no tests were run in this documentation pass.

**Disposition:** §69 deepens the existing EC-08 and R1/R3/R8 characterization. It does not close RFQ/offer/analysis/risk producer conformance, D02 R1–R8, EC-01–EC-12 or W1. W1/#521 remains OPEN / BLOCKING W2; no outbound RFQ dispatch or external contact is authorized or evidenced.



## Exact-head CI and TIA execution boundary — inventory §70

### Head and workflow results
- Documentation head: b330a456fb5f0bd08c74938548722d4961521343.
- All six visible pull_request workflow runs for this exact head completed successfully:
  - Project Activity Ledger: 49010113728.
  - EC-06 Owner Registry Transaction Tests: 49010113719.
  - Group Operating Systems Reference Persistence Tests: 49010113782.
  - Final Enterprise Batch Acceptance Tests: 49010113766.
  - EC-07 Producer-to-Foundation Mirror Tests: 49010113740.
  - FND-039–042 Workload Authentication Audit Tests: 49010113752.
- Final Enterprise job 150746961713 log explicitly reports 1,052 tests, 0 failures, 0 errors, 0 skipped; 125 acceptance modules; and the line “TIA tests are excluded. This batch validates D01-D09 and shared enterprise foundations.”

### TIA-specific tests visible inside the Final Enterprise workflow
- The same job has separately named earlier steps:
  - TIA counterparty schema migration/repository tests: 20 tests, OK.
  - Authenticated TIA request API acceptance tests: 17 tests, OK.
  - A 317-test shared Foundation regression group includes tests.test_tia_application among its modules; this is not the complete TIA application/service suite.
- Other steps include Foundation audit contract/adapters/UoW (58 tests), TIA D03 integration (11), authorized research/TIA D03 application integration (25), plus multiple EC-12 characterization and Foundation migration groups.
- The final 1,052-test one-shot suite explicitly excludes TIA tests. The separately named TIA steps are genuine TIA-related CI evidence but do not execute the focused RFQ/offer-intake/commercial-analysis/risk-review test modules inspected in §69 (no such step appears in this job log).
- Do not report “all TIA tests passed” or use the 1,052 count as a TIA test count. Correct statement: exact-head workflows passed; selected TIA counterparty/API/application-related test groups ran successfully; focused RFQ/offer/analysis/risk tests were not shown as executed by this workflow.

### Disposition
- CI success is repository regression evidence only. It does not resolve D02 append semantics, prove cross-store atomicity, production TIA composition, complete event coverage, or W1 acceptance.
- No runtime/test changes in this section; this is a workflow-log evidence extraction. D02 R1–R8 remain OPEN; EC-01–EC-12 PARTIAL / OPEN; W1/#521 OPEN / BLOCKING W2.



## Foundation approval workflow identity and atomicity — inventory §71

### Positive source pattern
- Re-fetched src/group_foundation/application.py and src/group_foundation/approval_workflow.py at the PR branch.
- FoundationApplication.create_approval_request_as resolves the trusted employee and delegates to AccessController.create_approval_request.
- ApprovalWorkflowMixin.create_scoped_approval_request constructs the request, then within one Foundation repository transaction writes the approval request and appends `approval_request.create` with deterministic event ID `audit:approval-request:create:{request_id}`.
- submit_approval_request validates requester, DRAFT status, active authority rule and evidence gates, then within one Foundation repository transaction updates the request to SUBMITTED and appends `approval_request.submit` with deterministic event ID `audit:approval-request:submit:{request_id}`.
- The deterministic IDs are transition-specific (create vs submit) and scoped by the stable approval request ID. The repository transaction composes the approval request state and its matching audit append on the Foundation repository boundary. This is a stronger local source pattern than TIAApplication._audit's fresh UUID helper.

### Boundary when invoked by TIA RFQ
- TIA uses deterministic approval request ID `APR-RFQ-{rfq_id}`; therefore repeated invocation before RFQ status update can find the same Foundation approval resource instead of creating a new approval request.
- Foundation create and submit are separate Foundation transactions, each with their own deterministic audit event IDs. The subsequent TIA RFQ save and `tia.rfq.submit_for_approval` append occur later, in a separate Foundation repository transaction, and TIA RFQ persistence uses a distinct TIA connection in the inspected fixture.
- This narrows duplicate approval-request creation risk, but does not make the overall RFQ submission one atomic cross-domain transition. If Foundation submit succeeds and the later TIA save/audit fails, the submitted approval resource and its Foundation create/submit events may remain while the RFQ is not yet READY_FOR_APPROVAL. The inspected tests do not fault-inject or recover this split state.
- If the RFQ row is already READY_FOR_APPROVAL with an approval reference, the early return bypasses another approval submission and TIA helper audit. The existing test checks returned RFQ equality but not exact audit event delta.

### D02 implications
- Deterministic Foundation approval workflow event IDs are a bounded example of source-owned transition-specific identity plus same-repository transactional state/audit writes. They are not a typed D02 append receipt, exact event read-back, or proof that all producers must use the same identity preimage.
- Do not conflate `approval_request.submit` (Foundation workflow event), `tia.rfq.submit_for_approval` (TIA application event), and `tia.rfq.dispatch` (approval action identifier). None proves external supplier delivery.
- No code/test/schema changes or tests run in this documentation pass.

**Disposition:** This is a positive, bounded Foundation pattern and a sharper RFQ partial-progress model, not W1 closure. D02 R1–R8 remain OPEN; EC-08 remains PARTIAL / OPEN; W1/#521 OPEN / BLOCKING W2.



## Foundation governance, identity lifecycle, evidence and SoD event identity — inventory §72

### Permission governance
- Source: src/group_foundation/permission_governance.py (blob 8a7d16a323c36a2923b17438442196d9e66d37ff).
- Authority-rule creation uses deterministic `audit:authority-rule:create:{rule_id}`; transition uses `audit:authority-rule:{rule_id}:{target}:{uuid4}`, so repeat of the same target transition mints a new event identity.
- Permission-definition creation uses deterministic `audit:permission-catalog:create:{permission_id}`; activation/retirement uses `audit:permission-catalog:{permission_id}:{target}:{uuid4}`.
- Role-permission grant uses mapping_id-based deterministic identity; revoke uses mapping_id-based deterministic identity. Create and revoke are separate event namespaces.
- Inspected writes and their audit append are inside the Foundation repository transaction. Existing tests/test_permission_catalogue.py (blob 3b95a091822e396acaa82be9e85f01bd65b4dc2c) verifies activation/retirement and effective access outcomes, but the focused file does not demonstrate retry-stable transition identity or append-fault/reopen recovery for these methods.
- Distinction: the grant/revoke event identity is stable per mapping resource and action namespace; authority/permission status transitions include a fresh UUID and therefore are not stable across invocation retry.

### Workforce identity lifecycle
- Source: src/group_foundation/workforce_identity.py (blob 14253c06b6bb19da29ac8a148b111705a7d58a28).
- Identity transition changes principal identity status in one repository transaction. For SUSPENDED/REVOKED it also revokes each active employee permission grant and appends one deterministic grant-revocation event per grant: `audit:identity:{identity_id}:{target}:grant:{grant_id}`; then appends a lifecycle event with fresh UUID: `audit:identity:{identity_id}:{target}:{uuid4}`.
- This is a multi-event semantic operation: identity status + zero or more grant revocations + one lifecycle summary. Grant-specific event IDs are deterministic for a given identity/target/grant; the lifecycle summary is not stable across retry.
- tests/test_postgres_foundation_workforce_repository.py (blob 80986ee3a267230e444f9ca9a8b7ade2cfb898e0) verifies PostgreSQL query-port composition, successful identity suspension, effective grant revocation and shared-UoW rollback across identity/session/capability/audit participants. It does not inject failure specifically after IdentityLifecycleService has appended one or more grant events and before the lifecycle summary/commit, nor prove retry identity.
- No proof here of all production composition variants or adapter-specific lost-COMMIT acknowledgement behavior.

### Evidence integrity check
- Source: src/group_foundation/evidence.py (blob 7e6378694d65ee288cbf1e8949860f31e508e572).
- Evidence registration uses deterministic `audit:evidence:register:{evidence_id}` while external object storage uses a fresh storage key. Source explicitly recognizes object storage and registry metadata have separate commit boundaries and performs compensation on registration failure.
- Integrity verification updates the evidence record and appends `evidence.integrity_check` with fresh UUID per check invocation inside repository transaction. Rechecking the same evidence is a new occurrence; no caller-supplied check operation ID is accepted.
- tests/test_approval_evidence_linkage.py (blob 8752b075424ec2a6d2f5865a92b158253be90b4d) covers evidence registration/verification, tampering detection and downstream approval denial. It does not establish stable event identity across repeated integrity checks or an append-failure/restart proof for the integrity event.
- The object storage/registry split is separate from D02 append receipt semantics; deterministic registration audit identity does not prove object-store atomicity.

### Separation-of-Duties policy registry
- Source: src/group_foundation/sod_policy_registry.py (blob f060886ad868a4b08a355a0d12f81fb5ef4e158b); tests/test_foundation_sod_sqlite_integration.py (blob ac22e4cca0cd6db154bb55f8d4a65723df542465); tests/test_foundation_sod_policy_registry.py (blob 2992ec0bf295cabcbe2f2b66b8cb84711418db05).
- Draft event ID is deterministic by policy_id/version; approval event ID is deterministic by policy_id/version. Both repository methods explicitly require the policy repository and Foundation repository to share the same SQLite connection and write policy state + audit inside the same Foundation repository transaction.
- Focused integration tests inject append-then-raise after the audit append for both draft and approval. They assert policy insert/status and audit event rollback, close/reopen the SQLite repository, and verify absence persists after reopen.
- This is a strong bounded local atomicity + deterministic identity example. It is not proof of true lost COMMIT acknowledgement, D02 typed receipts/read-back, or PostgreSQL implementation equivalence. The exception is raised before transaction exit, so rollback is observed rather than an already-committed transaction with lost acknowledgement.

### Cross-cutting classification
- Deterministic resource/action-derived event IDs are present for permission create, role grant/revoke, identity grant revocation, evidence register and SoD draft/approval.
- Fresh UUID transition IDs remain for authority-rule transition, permission-catalogue transition, identity lifecycle summary and evidence integrity-check occurrence.
- A semantic operation may emit multiple audit events (identity lifecycle). The stable per-grant event IDs do not make the lifecycle summary stable; do not infer one event ID per whole operation.
- The SoD tests provide actual append-then-error rollback/reopen evidence; the other reviewed suites mainly prove successful business outcomes, not injected audit-fault recovery.
- No runtime/test/schema/API/permission/event-class changes and no tests run in this documentation pass.

**Disposition:** §72 adds bounded Foundation producer patterns and fault-test differentiation. It does not settle retry identity policy for UUID-based transitions, prove every production sink composition, or close D02 R1–R8 / EC-01–EC-12. W1/#521 remains OPEN / BLOCKING W2.



## Decision/policy governance and registry producer identity — inventory §73

### Decision and policy governance
- Source: src/group_foundation/governance.py (blob 74f530364dffee027d72f3225966814066502d2e).
- Decision create, decision transition, policy create and policy transition all call one helper that generates `audit:{uuid4().hex}`. The helper receives action/resource/scope/actor/outcome/reason but no caller operation key or explicit correlation ID.
- Each mutation and helper append occur inside the same Foundation repository transaction. Resource IDs identify the decision/policy, but are not used in event_id; repeated successful transitions to distinct valid targets are separate semantic transitions, while ambiguous retry of one transition would mint another event ID.
- Trusted wrappers in FoundationApplication establish caller identity and Owner-only policy boundaries; lower-level DecisionPolicyService methods accept actor strings. Do not conflate the service helper's audit ID behavior with authentication-boundary event identity.
- tests/test_postgres_foundation_evidence_decision_policy.py (blob fae6da414336252e475984d9056342a1e2623882) proves PostgreSQL read-port lifecycle for decision and policy, status transitions, invalid transition rejection, audit-history filtering and a shared UoW rollback scenario across evidence/decision/policy/audit participants. It does not assert stable event identity on retry or inject a helper append failure for each of the four methods.
- Existing UoW rollback test is participant-level composition evidence, not an exact producer-specific lost-acknowledgement test.

### Registry creation producers
- Source: src/group_foundation/registry_service.py (blob f18607ac2a0b011de6d149deced1ea7492acd92a).
- One helper emits deterministic `registry:create:{resource_type}:{resource_id}` for group, company, business, legal entity, department, employee, role, assignment, principal identity and reporting relationship creation.
- Every register method wraps record creation and helper append in the repository transaction. The stable ID is resource/action-derived, not a random occurrence ID.
- tests/test_registry_owner_write_atomicity.py (blob 9fd5dc9fbcfed1447cbd4dd07759ff736ba17393) injects failure in the second Owner-write audit event and proves the Group record plus the first `registry.create.group` event are rolled back. This is the Owner-write composition path, not a parameterized failure matrix over every RegistryService.register_* resource type.
- Existing documentation for EC-06 identifies the same bounded transaction behavior and cautions that this is not a complete producer/failure matrix.

### Implications and safe follow-up
- Decision/policy governance is a generic fresh-UUID producer despite stable domain resource IDs; registry creation is deterministic resource/action identity. These are materially different patterns within Foundation.
- Both are Foundation repository transaction participants, but transaction participation alone does not prove D02 typed append receipt, exact identity read-back, restart reconciliation or retry identity semantics.
- The decision/policy service helper also carries free-text rationale into AuditEvent.reason; existing D04 minimization/bounded-field constraints remain controlling. No expansion or reclassification is implied.
- No runtime/test/schema/API/permission/event-class changes; no tests run in this documentation pass.

**Disposition:** §73 adds source-level distinctions and bounded test evidence for governance and registry creation. It does not close D02 R1–R8, does not establish all event class approvals under D05, and does not promote W1. W1/#521 remains OPEN / BLOCKING W2.



## Authorization decisions, scoped grants and request-boundary audit behavior — inventory §74

### AccessController business authorization
- Source: src/group_foundation/access_control.py (blob 67bdb1cce24642e6f7e2071e45376afb3b902f13).
- Business permission grant uses deterministic `audit:{grant_id}`; revoke uses deterministic `audit:revoke:{grant_id}`. Each mutation and audit append is in the Foundation repository transaction.
- `require(actor_id, permission, business_id)` emits authorization-evaluation events, not downstream business mutation events. In the current branch source, every inspected denial constructor (missing Business, inactive/missing permission, unknown employee, missing assignment, role-permission, inactive identity, missing grant and missing Owner approval) uses a fresh UUID expression. The allowed constructor also uses a fresh UUID.
- This current-branch source differs from the 2026-12-10 current-main characterization document, which described length-derived IDs for selected branches. That older characterization is not copied forward as current-branch fact; exact source blob above controls this inventory row.
- Denial branches use inherited `_append_denial_audit`: append failure is suppressed after a fixed safe diagnostic, preserving the original AccessDeniedError/RecordNotFoundError. Allowed append is direct inside a repository transaction; an append exception propagates and transaction outcome remains subject to the legacy `append_audit -> None` contract.
- `tests/test_foundation.py` (blob 8ef7bca190c7d3dea5e8fad59538d6fc70d52901) covers ordinary allow/deny and grant/revoke behavior, but does not provide a focused AccessController Business allowed-path append-failure / exact read-back / retry-identity matrix.

### ScopedAccessMixin and scoped permission grant
- Source: src/group_foundation/scoped_access.py (blob 65e91f792ca0666064f9faedc876c2edf404b035).
- Scope authorization allowed/denied events use fresh UUID IDs. The denial helper is best-effort and preserves the primary denial; allowed append is direct and propagates failure.
- Scoped grant create/revoke currently use fresh UUID event IDs (`scoped-grant-created:{uuid4}`, `scoped-grant-revoked:{uuid4}`) even though the durable grant_id is available. Grant mutation and audit append share the repository transaction.
- `tests/test_scoped_access_control.py` (blob 52aece8261fb99987c4311f58c9670e13f14dfd5) contains selected denial-append-failure tests and SQLite grant/revoke rejection + append-then-error rollback/reopen tests. Those tests prove local mutation/audit rollback for the scoped grant cases; they do not prove D02 typed receipts, a committed transaction with lost COMMIT acknowledgement, or stable event ID across caller retry.
- The same test file explicitly checks that denial append failure preserves AccessDeniedError/RecordNotFoundError and emits a payload-safe diagnostic. It does not make that diagnostic a durable incident/alert channel.

### RequestAuthenticationGuard boundary events
- Source: src/group_foundation/request_boundary.py (blob c2849cd7aa149527340b4f8b699201f785835a39).
- The request correlation ID is generated or accepted at authentication entry, validated, and bound via `correlation_context` before credential validation. Authentication-failure and request-boundary-denial event IDs are separately generated fresh UUIDs; the event's correlation is inherited from ambient context, not used as event identity.
- Missing credential, malformed claims, post-authentication context validation failure and later request-context denial have distinct event actions/paths. A post-authentication context failure may first revoke the newly created session, then append the boundary-denial event; these are separate events and not one atomic semantic transition in this source.
- The boundary helper calls `repository.append_audit` directly without the scoped best-effort denial wrapper or a local transaction. The focused `tests/test_request_boundary.py` (blob 772629dd87de4ca748a4ee85f941dd110154cfe0) explicitly names `test_missing_credential_audit_append_rejection_replaces_known_denial` and `test_verifier_failure_audit_append_rejection_replaces_authentication_error`: append failure propagates and replaces the intended caller-visible denial/authentication error. Other tests verify correlation linkage and that credential material is not copied into audit evidence.
- Thus request-boundary denial append behavior is materially different from AccessController/ScopedAccessMixin denial handling. Do not generalize the best-effort preservation result across all Foundation authorization/authentication producers.

### Cross-cutting D02 implications
- Keep business mutations, scoped grant/revoke mutations, authorization evaluations, and authentication/request-boundary denials as separate producer semantics.
- Correlation linkage is not source-event idempotency. Current UUID-per-evaluation and UUID-per-boundary-event behavior does not establish stable retry identity.
- Legacy append returns no typed receipt; direct append exceptions may be ambiguous if the write committed before response loss. Best-effort suppression means denial persistence can be unconfirmed; direct propagation means the primary caller error may be replaced.
- The request-boundary producer's direct append/failure ordering needs explicit D02 treatment alongside EC-01 identity/session revocation and EC-02 authorization. No new D05 event/action eligibility is inferred.
- No runtime/test/schema/API/permission/event-class changes; no tests run in this documentation pass.

**Disposition:** §74 records current-branch source behavior and the exact fault-test split. It does not authorize changing denial propagation, event identity, transaction handling or boundary semantics. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## TIA ToolBroker invocation audit lifecycle — inventory §75

### Concrete Foundation sink
- Source: src/tia/agents/audit_sink.py (blob e9c66bb7acf0f890dd1426b55e566ae38d01b50e).
- `FoundationRegistryToolAuditSink.record_attempt` validates required strings and a typed Foundation Scope, derives one opaque scope key (Business, else Company, else Group), and appends Foundation AuditEvent with fixed `action=tia.tool.invoke`, `resource_type=tia_tool_invocation`, and task_id as resource_id.
- Each call mints fresh `tia-audit:{uuid4()}`; the supplied attempt_id, idempotency_key and correlation_id are metadata, not event identity. It passes correlation_id explicitly but returns no receipt and performs no read-back or transaction management.
- The source currently duplicates task_id in the free-form reason alongside tool_id, idempotency_key, payload_digest, approval_ref and optional attempt_id. This is a source fact; D04 minimization disposition remains controlling and no source edit is authorized here.
- The sink accepts injected RegistryRepository and checks append_audit is callable; this does not establish a production repository composition or durable provider.

### ToolBroker sequencing and operation-vs-audit outcomes
- Source: src/tia/agents/tool_broker.py (blob 3cf8f1d422fc27115fd5a6146c36df7f95be40b6).
- Before claim/start audit, the broker performs local tool/capability/effect/idempotency/payload/approval/adapter checks and a per-call Foundation authorization. Policy-bound effectful calls additionally require destination fencing support and an atomic lease-aware invocation ledger.
- The broker claims the invocation ledger before appending `started`. The adapter is entered only after the start append returns normally. If start append raises, the broker retains the claim as `started`, returns an unresolved-acknowledgement error, does not enter the adapter/secret gateway, and blocks same-identity retry pending reconciliation.
- After adapter entry, a successful result is committed to the invocation ledger before `completed` audit append. If the terminal append fails, the operation result is already recorded but Foundation audit delivery is unresolved; the broker reports reconciliation required. A later read-only replay may append a new `idempotent_replay` event; it does not prove or repair the missing original `completed` event.
- On adapter exception after entry, the ledger transitions to `outcome_unknown`; an optional provider reconciliation hook runs before the terminal `outcome_unknown` audit. Hook failure can prevent that audit attempt. These are separate operation-state, reconciliation-hook and Foundation-audit outcomes.
- Pre-provider `ToolAdapterNotStarted` is treated separately: broker attempts to mark not-executed and append terminal audit, but preserves the original denial if ledger/audit bookkeeping fails; fixed diagnostics are best-effort, not a durable incident channel.
- ToolBroker audit actor uses `context.worker_id or context.role.role_id`; the adapter invocation arguments use `context.role.role_id` as actor_id. Role-only attribution is not a human employee identity, and actor provenance remains a D02/D05 issue. Task correlation, attempt ID, idempotency key, worker ID, role ID and Foundation event ID are distinct references.

### Focused test evidence
- `tests/test_tia_tool_broker.py` (blob 5c0033d38fe0b97f816d31d4f67fc8e71f6aef8d) includes policy-bound worker/attempt attribution and fencing tests.
- The existing exact test `test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay` simulates append-then-error and asserts one stored start event, retained claim, no adapter call and blocked retry. `test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract` simulates failure before append and likewise retains the claim because the sink cannot classify definite rejection.
- Existing coverage also characterizes adapter timeout as `started` then `outcome_unknown`, completed-audit failure after operation completion, and read-only replay outcomes. These use the broker's fake audit sink; they do not prove the concrete Foundation sink's persisted receipt/read-back or production adapter behavior.
- No focused current test proves stable Foundation event ID across retry/restart, exact same-event read-back, typed append outcome, or an independent durable exception/alert path.

### Disposition
- Preserve TIA ToolBroker `tia.tool.invoke` as EC-08 Foundation AuditEvent, distinct from Group Tool PreparedGroupToolAuditEvent/witness, SecretAccessAuditEvent, and EC-09 provider/model accounting outboxes.
- Keep operation outcome separate from Foundation append acknowledgement. A known `started`/`completed`/`outcome_unknown` ledger state does not prove its corresponding Foundation event committed.
- D02 identity, typed acknowledgement/read-back, actor mapping, scope completeness, D04 metadata minimization and D01 UNKNOWN/operational handling remain open. No behavior change, migration or production activation is made.

**Disposition:** §75 adds current-branch source sequencing and test boundaries only. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Foundation authentication, session and external-identity lifecycle — inventory §76

### Authentication outcomes and session creation
- Revalidated `src/group_foundation/application.py` against current-main baseline `298d551de3e6c2eb998dfac44131bd2e618e6170`; source blob `222590f30a1e7f61f5344c4ec3842dd8cc656ad2`.
- `FoundationApplication.authenticate` emits separate `identity.authentication.failure` (SYSTEM / `authentication_attempt:credential_attempt`) and `identity.authentication.denied` (SYSTEM / `principal_identity:{principal_id}`) events. Both use fresh UUID event IDs through `_append_audit_in_transaction`; an append exception can replace the original authentication/denial exception.
- `authenticate_virtual_agent` separates credential/replay failure (`identity.workload.authentication.failure`), inactive/non-virtual principal denial (`identity.workload.authentication.denied`) and missing active role/scope assignment (`identity.workload.assignment.denied`). The first two use SYSTEM attribution; assignment denial uses the resolved employee. Each invocation mints a fresh event UUID and appends before raising the public denial. Append failure therefore remains a distinct failure path and can replace the intended denial.
- Successful workforce and workload authentication create an `IdentitySession` and append the corresponding success event inside one `repository.transaction()`. The session ID is created by the authentication boundary; the audit event ID is independently fresh UUID. The SQLite rollback evidence is local to the selected repository/store connection and does not establish D02 typed acknowledgement, stable retry identity or production composition.
- Assignment evaluation is a read/check preceding the success transaction; no single source transition identity is passed through credential replay protection, session creation and the audit event.

### Session lifecycle and inventory
- Self logout, Owner administrative revoke, bulk employee-session revoke and immediate boundary-validation revoke each mutate session state and append one Foundation event inside a repository transaction. Their event IDs are fresh UUIDs; bulk revoke emits one event per actually revoked session, not one operation-summary event.
- Session inventory obtains/redacts the session list before entering the transaction that appends `identity_session.inventory`; therefore the audit record is an access occurrence, not an atomic snapshot receipt or proof of the exact returned result.
- `resume_session`, `verify_csrf_token` and `_trusted_employee_id` perform session/binding/workforce checks without appending an event in these methods. This is a bounded source observation; D05's required mapping of missing-session and unauthorized inventory/revocation attempts remains a separate coverage question, not an inferred exemption.
- Existing `tests/test_session_administration_atomicity.py` provides SQLite reference evidence for: session inventory append-then-error rollback; bulk revoke rollback when the second session revoke fails; admin revoke append rejection rollback; admin revoke BaseException rollback; and self-logout append rejection rollback. These prove selected local rollback paths only. They do not exercise lost COMMIT acknowledgement, stable retry identity, typed receipt/read-back or production adapter composition.
- The same test file proves authentication-failure audit is visible after reopen and inventory audit survives reopen. Its authentication-failure assertion is positive persistence evidence, not append-fault recovery evidence.

### External identity binding and state changes
- `bind_external_identity` verifies an already-active workforce identity, then adds the binding and appends `external_identity.bind` in one repository transaction. The event ID is fresh UUID; no durable caller transition/idempotency key is supplied.
- `set_external_identity_active` changes binding state in one transaction. Deactivation additionally revokes each active session for the bound employee and appends one `identity_session.revoke_external_identity` event per revoked session, followed by `external_identity.state`. Reactivation changes only binding state; it does not reactivate previously revoked sessions.
- The bounded tests inspected in `tests/test_trusted_identity.py` exercise binding-store validation, issuer/audience/claim validation and inactive/unmapped subject rejection. They do not provide an application-level bind/deactivate append-fault matrix, exact event tuple assertions, reopen reconciliation or lost-COMMIT-ack proof for the multi-session deactivation path.
- D05 EC-01 distinguishes the external binding state event from linked session revocations and from EC-02 permission-grant revocations. Preserve those separate source events; do not merge or infer witness/acceptance obligations beyond the exact approved row dispositions.

### Cross-cutting D02 and D05 implications
- Across the reviewed methods, source event IDs are fresh per emitted event, while session ID, principal ID, issuer/subject binding, employee ID and correlation references identify resources or context; none is passed as a stable semantic-transition identity for retry.
- The transaction blocks establish selected same-repository atomicity in the SQLite reference composition. They do not prove all stores share a physical transaction in every deployment, nor typed COMMITTED/REJECTED/UNKNOWN acknowledgement, exact event read-back, restart reconciliation or authoritative absence.
- Denial-path append behavior is not uniform across producers. Do not generalize the existing workload-authentication FND-039–042 fault characterization to every workforce-authentication, external-identity or session producer.
- Required bounded follow-up: exact event tuple and fault matrix for workforce auth denial, workload principal/assignment denial, external bind, binding deactivate/reactivate and each linked session revoke; prove behavior after adapter reopen and after commit acknowledgement loss; enumerate unrecorded session validation/authorization denials against D05; establish the concrete approved repository/store composition. Behavior-changing fixes remain blocked pending D02 + Architecture/Security semantic disposition.

**Disposition:** §76 records source ordering, identity references and existing SQLite test limits only. No runtime/test/schema/API changes, no tests run in this documentation pass, no producer row promoted to CONFORMANT, and no new D05 eligibility inferred. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Request-boundary denial and workforce identity lifecycle — inventory §77

### FND-032 / FND-033 request boundary
- Reconciled `src/group_foundation/request_boundary.py`, D05-W1-EC01-002 and the current-main FND-033 append-failure revalidation.
- FND-032 missing/blank credential emits the separate `identity.authentication.failure` event with SYSTEM actor, generic credential-attempt resource, identity scope and fresh UUID. It is not FND-033.
- FND-033 `request.authentication_boundary.denied` applies only to two characterized paths: immediate trusted-context validation after successful authentication, and `require_context` revalidation of an existing AuthenticatedRequest. D05 has closed only this exact row-level classification as EC-01 / WITNESS_REQUIRED for future implementation; the runtime/technical controls remain open.
- The FND-033 tuple remains SYSTEM / `authenticated_request` / correlation ID as resource ID / opaque `identity` scope / denied / fixed generic reason. The event ID is freshly randomized. AuditEvent correlation is inherited from the active correlation context; correlation is not event identity.
- Path A ordering is session revocation plus its separate `identity_session.revoke_boundary_validation_failure` append, followed by FND-033 append. If the revocation step fails, FND-033 is not attempted; if FND-033 append fails, it replaces the known denial. Path B directly appends FND-033 with no local transaction, catch, typed receipt or exact read-back; append failure likewise replaces the denial.
- Existing `tests/test_request_boundary.py` covers positive correlation and event behavior, immediate session revocation, and rejection of a revoked session. The focused file has no append rejection, append-then-error, lost-COMMIT-ack or exact same-event read-back test for either path. Separate tests explicitly show missing-credential and verifier-failure append rejection replaces the known denial/authentication exception.
- Preserve the D05 exact boundary. Invalid envelope/correlation syntax, missing credentials, credential verifier failure and unrelated application denials are not silently added to FND-033.

### FND-034 / FND-035 workforce identity lifecycle
- `IdentityLifecycleService.transition` requires the configured Owner actor, validates the status transition and reason, then updates the principal identity inside one repository transaction.
- Suspension/revocation also revokes each active permission grant for the employee and appends one deterministic `access.revoke.identity_lifecycle` event per grant (EC-02), then appends a separate `identity.lifecycle.transition` event (EC-01) with a fresh UUID. Preserve the distinction and the shared transaction boundary; do not merge or double-count the two policy classes.
- The source-level transaction groups identity state, linked grant revocations and both event families. Existing PostgreSQL shared-UoW coverage `test_identity_session_workforce_capability_authorization_and_audit_share_one_uow` manually composes workforce, binding, session, capability and audit participants and proves commit/rollback across that explicit UoW. It does not invoke `IdentityLifecycleService.transition` itself or prove its producer-specific event identity/fault matrix.
- No focused lifecycle-service test was identified in the reviewed search that injects append rejection, append-then-error or lost COMMIT acknowledgement at each linked grant event and the final identity transition event. The fresh UUID lifecycle summary remains unstable across caller retry; deterministic grant event IDs are tied to grant + target status, not a generic transition receipt.

### D02 / D05 disposition
- FND-033 D05 policy classification is CLOSED only for the exact action and two call paths; its D02 stable identity, typed acknowledgement, same-event resolution, denial preservation and fault coverage remain OPEN.
- FND-032 remains a distinct authentication-failure producer; FND-034 remains EC-02 permission revocation; FND-035 remains EC-01 identity lifecycle. Their exact finite policy boundaries must remain unchanged.
- Required follow-up: fault-test both FND-033 paths and the preceding session-revoke step; test IdentityLifecycleService at every linked grant append and final summary append; prove rollback/reopen and true lost-COMMIT-ack resolution; preserve opaque identity scope and D04 minimization; enumerate other callers/outcomes against D05.
- No behavior-changing fix, event migration, witness mapping, scope resolver or production activation is authorized by this source review.

**Disposition:** §77 is source/decision/test reconciliation only. No runtime/test/schema/API changes and no tests run in this documentation pass. No producer row promoted to CONFORMANT. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Provider usage-overrun approval artifact lifecycle — inventory §78

### Exact producer boundaries and authority
- Revalidated current branch `src/group_foundation/approval_workflow.py` (blob `a7372990c0674e15e228c0479c42801a86ba39ed`) against D05 row-level dispositions FND-018, FND-023 and FND-026 and the D05 EC-03 approval decision.
- FND-018 `provider_usage_overrun_artifact.create` remains FOUNDATION_ONLY. Creation binds one immutable case artifact to the exact approval_request_id, requires PENDING state and executes approval-request creation, artifact persistence and create audit append in a repository transaction. The artifact ID is freshly generated as `foundation-usage-overrun:{uuid4()}`; the audit event ID is deterministic from that generated artifact ID.
- FND-023 `provider_usage_overrun_artifact.approve` is WITNESS_REQUIRED for future implementation only. It is emitted only from an approved final Owner decision for the exact usage-overrun action and pending artifact. The same repository transaction records the Owner ApprovalRecord, changes the approval request, activates the artifact and appends the artifact-approve event. Event ID is deterministic from artifact ID; actor is the configured Owner.
- FND-026 `provider_usage_overrun_artifact.revoke` is WITNESS_REQUIRED for future implementation only. It requires the configured Owner, a non-empty reason, an existing approved request for the exact usage-overrun action and an APPROVED artifact. Artifact state update and revoke audit append share one repository transaction. Event ID is deterministic from artifact ID; actor is the configured Owner.
- The artifact is immutable for case binding and financial terms; only state/revocation metadata can change. It is case-bound evidence supporting an approval, not the approval decision itself. Approval/revocation does not prove provider settlement or any external action.

### Existing test evidence and precise limits
- `tests/test_foundation_usage_overrun_workflow.py` (blob `875ff469fbd0315a3d0cd8a10d3f5d16cf00f159`) covers Owner-only final activation/revocation, reviewer denial, artifact required before submission, exact verifier behavior, and rollback when artifact persistence fails during final Owner decision.
- The workflow test closes/reopens SQLite after a successful revoke and confirms REVOKED state persists. This is reopen evidence for artifact state, not exact audit event read-back or append-acknowledgement recovery.
- The focused workflow test does not inject `append_audit` rejection, append-then-error or lost COMMIT acknowledgement for create, approve or revoke; it does not assert the exact event tuple and same event ID after restart/retry.
- `tests/test_postgres_foundation_provider_usage_overrun.py` (blob `81ac6abcfbeb5d7fac8febb41fc59ce62549ab60`) covers PostgreSQL artifact CRUD, exact Draft/Business binding, state transition guards, and a manually composed UoW rollback test. That UoW test manually adds an artifact and an AuditEvent then forces rollback; it does not invoke the production `ApprovalWorkflowMixin` create/approve/revoke methods or prove their exact audit append-fault behavior.
- `tests/test_foundation_usage_overrun_approval.py` covers SQLite round-trip, stale compare-and-set rejection, immutability, expiry and revocation semantics. Those repository/model tests are not producer audit conformance tests.

### D02 identity, acknowledgement and recovery implications
- Approve/revoke event IDs are deterministic only relative to the artifact ID. The artifact ID itself is randomly minted during create; a retried create request does not receive a caller-supplied stable operation ID or same-event lookup/replay path in the reviewed method.
- Deterministic event ID construction is not by itself proof of idempotent append semantics, exact content match/conflict handling, typed COMMITTED/REJECTED/UNKNOWN receipt or authoritative read-back after an ambiguous acknowledgement.
- The create event contains the minimum artifact reference/action/outcome fields in the reviewed constructor; no provider/tool/cost/digest payload is copied into its reason. Approve event carries no free-text rationale; revoke event includes the caller-supplied revocation reason, which remains subject to the controlling D04 minimization decision and must not be assumed witness-eligible.
- The source uses repository transactions, but the existing PostgreSQL test only proves explicit participant composition/rollback. Exact production composition and adapter behavior for the ApprovalWorkflowMixin path remain to be established.
- Required follow-up: fault inject append rejection, append-then-error and lost COMMIT acknowledgement separately at create, final Owner approval (both artifact-approve and approval-request-decision appends) and revoke; prove atomic rollback/commit resolution, exact tuple/content read-back, duplicate retry behavior and reopen recovery on the approved adapter; preserve the distinct FOUNDATION_ONLY create and WITNESS_REQUIRED approve/revoke policy rows.
- No inference that an approval enables settlement, provider activation, external spend or any other guarded action. D05 policy disposition does not authorize a live witness mapping.

**Disposition:** §78 is bounded source/test/D05 reconciliation only. No runtime/test/schema/API changes, no tests run in this documentation pass, no producer row promoted to CONFORMANT, and no witness implementation authorized. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Foundation SoD policy version lifecycle — inventory §79

### Exact EC-04 source rows and authority
- Revalidated `src/group_foundation/sod_policy_registry.py` (blob `f060886ad868a4b08a355a0d12f81fb5ef4e158b`), `tests/test_foundation_sod_sqlite_integration.py` (blob `ac22e4cca0cd6db154bb55f8d4a65723df542465`), D05-W1-EC04-001 and exact row dispositions FND-058/FND-059.
- FND-058 `foundation.sod_policy.create_draft` is FOUNDATION_ONLY. It requires a typed immutable `SeparationOfDutiesPolicy`, the exact same SQLite connection as the Foundation repository, a registered employee actor and an existing Group. It inserts a new policy/version row and appends a deterministic event ID `audit:foundation-sod-policy:draft:{policy_id}:{version}` inside the Foundation repository transaction.
- FND-059 `foundation.sod_policy.approve` is WITNESS_REQUIRED for future implementation only. It requires the same SQLite connection, an existing DRAFT version, and successful verification of the exact current Foundation Owner approval plus evidence integrity. It performs a compare-and-set DRAFT→APPROVED update and appends deterministic event ID `audit:foundation-sod-policy:approve:{policy_id}:{version}` in the same Foundation transaction. Actor is the configured Owner; scope is the exact `group:{group_id}`.
- Preserve the class distinction: the approval workflow's permission/action identifier is `foundation.sod.policy.approve` (EC-03 approval request), while the SoD policy registry audit action is `foundation.sod_policy.approve` (EC-04 control-configuration event). They are linked by approval_request_id/evidence reference but are not one event or one class.
- Policy versions are append-only. Latest-version reads are authoritative: a latest DRAFT or RETIRED version blocks fallback to an earlier APPROVED version. Do not collapse policy ID/version into a mutable single record.

### Existing failure and persistence evidence
- The focused SQLite integration suite has three tests: read-only real Owner-approval/policy/evaluator integration; draft append-then-error rollback; and approval append-then-error rollback.
- Both fault tests call the original `append_audit` successfully, then raise before the transaction exits. They verify the policy insert or DRAFT→APPROVED status and audit row are rolled back, close/reopen the SQLite database, and verify the same absence/state after reopen.
- This is strong bounded rollback evidence for append-then-error before transaction commit in the tested same-connection SQLite reference composition. It is not a simulated lost COMMIT acknowledgement after the transaction has durably committed, nor typed D02 receipt/read-back, duplicate retry or content-conflict proof.
- The integration setup exercises the upstream EC-03 approval request, evidence registration/integrity verification, independent reviewer, Owner final decision, and then SoD registry draft/approval. The evaluator uses the latest approved policy and exact Owner approval/evidence binding; its candidate verification test is read-only and confirms no assignment/evidence/audit mutation.
- No PostgreSQL SoD policy registry implementation or producer-specific PostgreSQL append-fault test was identified in this bounded review. Do not generalize the SQLite connection proof to another adapter or production composition.

### D02 / D04 / D05 implications
- The deterministic event IDs are stable from policy ID + version for each distinct draft/approve action, but no explicit caller-supplied transition ID, typed append receipt or exact same-event read-back is exposed by this producer method.
- The approve event reason includes the Foundation approval request ID. Keep it as the bounded linkage reference only; do not copy canonical policy content, incompatible-role pairs, evidence bytes or employee assessment material into the audit event.
- D05 has already settled the policy boundary: FND-058 FOUNDATION_ONLY; FND-059 WITNESS_REQUIRED. Do not re-open FND-058 as a witness candidate or treat FND-059's policy disposition as authorization for a live mapping.
- Required follow-up: preserve exact Group scope and Owner/evidence binding; add or identify accepted-adapter evidence for durable commit-ack loss, exact event read-back/conflict and restart/retry; reconcile any alternate repository composition before claiming adapter-wide conformance.

**Disposition:** §79 is bounded source/decision/test reconciliation only. No runtime/test/schema/API changes, no tests run in this documentation pass, no producer row promoted to CONFORMANT, and no witness mapping authorized. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Evidence registration, integrity and access-event boundaries — inventory §80

### EC-05 and exact D05 boundary
- Revalidated `src/group_foundation/evidence.py` (blob `7e6378694d65ee288cbf1e8949860f31e508e572`), `tests/test_evidence_registry.py` (blob `ba6f51d21944b524ce28a322f1b9e25a9fe62b21`), `tests/test_trusted_identity.py`, D05-W1-EC05-001 and exact row dispositions FND-056/FND-057.
- FND-056 `evidence.register` and FND-057 `evidence.integrity_check` are EXCLUDED_WITH_REASON from the organizational-scope witness schedule because their scope is a resource-reference key `{resource_type}:{resource_id}`, not canonical Group/Company/Business scope. They remain native EC-05 Foundation evidence records/events; exclusion is not deletion, omission from native audit, or permission to infer organizational scope.
- D05 EC-05 separately includes facade access actions `evidence.metadata_read`, `evidence.integrity_verify` and `audit_history.read`. Keep these access attempts distinct from the content registration event, integrity-check result, EC-03 evidence references, EC-10 witness records and EC-11 completeness/recovery proof. No download/export producer is inferred.

### Registration: content-first and compensation boundary
- `EvidenceRegistryService.register` validates uploader registration, supported target-resource existence, evidence ID uniqueness, filename/content/size constraints, then writes bytes to the content store before opening the Foundation metadata/audit transaction.
- The content-store receipt is checked against submitted byte count and SHA-256 before metadata persistence. A mismatch triggers scoped deletion; if cleanup also fails, the primary mismatch error is preserved and the cleanup failure is attached as cause, with a possible orphan.
- Metadata insert plus deterministic `audit:evidence:register:{evidence_id}` append share a Foundation repository transaction. On any BaseException from that transaction, the service attempts content deletion compensation; if compensation fails, it re-raises the original registration failure with cleanup failure as cause. This can still leave an orphan requiring read-only discovery/operator review; no automatic orphan deletion is authorized.
- Existing evidence-registry tests cover registration audit append rejection compensation, append-then-error rollback, BaseException compensation, failed compensation/orphan reporting, receipt mismatch plus cleanup failure, filesystem/SQLite restart and content integrity. They do not prove independent object-store/metadata atomic commit or durable cross-store lost-ack resolution.

### Integrity result vs integrity access
- `verify_integrity` reads scoped bytes, calculates size/SHA-256, then transactionally updates the EvidenceRecord status and appends `evidence.integrity_check`. That result event uses a fresh UUID per verification attempt; its reason is a fixed verification note, not content bytes.
- The trusted application facade first appends `evidence.integrity_verify` access outcome and only then calls the verifier. A failed access-audit append prevents verifier invocation; a verifier failure after the allowed access append leaves the access event without a corresponding integrity result. Preserve this as two distinct lifecycle events, not a single success/failure event.
- Existing tests prove integrity status + result audit rollback together on SQLite append failure and append-then-error; read-only `check_integrity` does not mutate evidence/audit; verifier failure after allowed access leaves only the access event.

### Exact-scope authorization and read-boundary gaps
- `register_evidence_as` derives trusted employee identity and calls `EvidenceRegistryService.register`; neither facade nor service invokes the exact-scope `require_scope` authorization path. The focused test `test_register_evidence_as_currently_does_not_require_exact_scope_permission` deliberately registers Business evidence without a scoped grant and labels this a characterization of the current gap, not desired policy.
- Metadata and integrity access permit the uploader or enrolled Owner. `test_uploader_metadata_read_is_currently_allowed_outside_active_business_scope` demonstrates an uploader can read evidence for another Business outside active Business scope. This is not exact-scope authorization proof.
- Access audit events use fresh UUIDs. A missing-record read is recorded as denied; unauthorized cross-uploader access is recorded as denied. Append failure on metadata/history access can replace the intended denial or prevent the metadata result from returning. These are evidence-access occurrence events, not proof of complete history.
- D05 requires exact-scope authorization review and negative cross-scope tests before technical acceptance. No access, download or export permission is granted by this inventory.

### D02/D04 follow-up
- Required: define exact actor/resource/scope authorization for registration, metadata and integrity access; add negative cross-scope and Owner/uploader boundary tests; fault-test content receipt mismatch, metadata commit ambiguity, audit rejection/lost acknowledgement, failed compensation and orphan discovery; preserve access-event vs integrity-result ordering; prove accepted-adapter durability and exact event resolution; preserve evidence bytes outside audit metadata.
- Audit-history access remains a request/access event only. Filtered Foundation history does not prove pinned snapshot, high-water mark, expected count, gap/duplicate detection or terminal completeness. No complete-history claim or export/download capability is inferred.

**Disposition:** §80 is bounded source/decision/test reconciliation only. No runtime/test/schema/API changes, no tests run in this documentation pass, no producer row promoted to CONFORMANT, and no witness mapping or access expansion authorized. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.



## Owner audit-history access and completeness boundary — inventory §81

- Revalidated `FoundationApplication.audit_history_as_owner`, `audit_history`, `RegistryRepository.list_audit_events` and `tests/test_audit_history.py` (blob `2177ea7674a0ac4ddb48ad3db21cffdb85e72cf4`), with the focused trusted-identity denial tests.
- The facade first appends `audit_history.read` using a fresh UUID, employee actor, resource type `audit_history`, resource ID supplied filter or `*`, fixed scope `governance:audit`, and outcome allowed/denied based on enrolled Owner identity. A non-Owner denial event is appended before AccessDeniedError is raised; if append fails, the append exception replaces the intended denial.
- Owner history is returned only after the access event append succeeds. The underlying repository API supports optional equality filters on correlation ID, resource type and resource ID; it returns the filtered event tuple, with no cursor, pinned snapshot, high-water mark, expected count, gap/duplicate detection or terminal completeness token.
- `tests/test_audit_history.py` covers reconstruction by correlation, combined resource filters, SQLite reopen and empty result for unknown correlation. `tests/test_trusted_identity.py` covers Owner allow/non-Owner deny, audit append failure replacing denial, and positive audit behavior. These tests do not establish completeness, append lost-ack recovery or exact read-event retry identity.
- Preserve the D05 EC-05 boundary: `audit_history.read` is an access-attempt record only. It is not a read receipt proving that all relevant Foundation events were returned, and it is not EC-11 recovery/completeness evidence. No export/download producer or permission is inferred.
- Required follow-up: retain explicit UNKNOWN / NOT_PROVABLE for incomplete or filtered history; separately define any future snapshot/cursor/completeness contract under the authorized D02/D05 decision process; fault-test allowed/denied read-audit append rejection and ambiguous acknowledgement without replacing a known denial; do not silently broaden Owner-only access or query permissions.

**Disposition:** §81 is source/test boundary reconciliation only. No runtime/test/schema/API changes, no tests run in this documentation pass, no producer row promoted to CONFORMANT, and no history-completeness or export permission authorized. D02 R1–R8 and W1/#521 remain OPEN / BLOCKING W2.

## EC-06 Owner registry producer/test reconciliation — inventory §82

### D05 boundary and source separation
- Controlling policy decision: `docs/implementation/W1_D05_EC06_REGISTRY_RECORD_CREATION_DECISION.md`, D05-W1-EC06-001, APPROVE-WITH-CONDITIONS — policy-class boundary only.
- The eight EC-06 resource types are exactly: `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, and `reporting_relationship`.
- `principal_identity` remains EC-01; `assignment` remains deferred for separate D05 disposition. Although the current RegistryService and Owner-wrapper source also contain those resource paths, they are not included in this EC-06 eight-resource test population.
- `RegistryService._record_registry_creation` emits deterministic `registry:create:{resource_type}:{resource_id}`, actor `SYSTEM`, action `registry.create.{resource_type}`. Owner wrappers append a distinct `registry.owner_write.{resource_type}` event attributed to the authenticated enrolled Owner employee. The Owner-write event ID currently includes a fresh UUID suffix; resource identity is not a stable retry identity for that second event.
- For a single-resource Owner wrapper, registry creation and Owner-write append are enclosed by the Foundation repository transaction. `create_company_and_business_as_owner` encloses both record creations and both Owner-write events in one outer repository transaction. This is repository-level reference behavior, not evidence of production adapter composition or D02 typed acknowledgement.

### Exact focused workflow and assertions
- Workflow: `.github/workflows/w1-ec06-owner-registry-tests.yml`; it runs `PYTHONPATH=src:tests python -m unittest -v tests.test_strategy_company_provisioning`.
- Exact-head run on `7c0cdef05ac464d029f283cc3a1247a37cfde61c`: run [49011945254](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49011945254), job `ec06-owner-registry-tests` succeeded; log reports 21 tests, 0 failures/errors.
- The test module has 21 methods in total. Three methods directly exercise the EC-06 Owner registry wrappers; the remaining methods principally exercise Company Factory provisioning and its separate `company_factory.provision` workflow.
- `test_owner_registry_writes_preserve_exact_system_and_owner_event_tuples_for_all_ec06_resources` invokes each of the eight in-scope Owner wrappers and asserts exactly two events for each resource. It checks the exact SYSTEM event ID/actor/action/resource/scope/outcome tuple and the Owner event actor/action/resource/scope/outcome, plus the Owner event ID prefix. It therefore checks the positive source tuples and the expected scope key for each tested call.
- `test_owner_registry_write_append_rejection_and_append_then_error_roll_back_all_ec06_resources` covers both injected rejection and append-then-error for the Owner event across all eight resource types. Each subcase asserts the newly created resource is absent and no event for that resource remains.
- `test_compound_company_business_owner_write_rolls_back_both_records_and_all_four_events` injects append-then-error after the Business Owner event has been appended; it asserts both Company and Business records and all four registry events are absent.
- These tests use the SQLite reference repository fixture. The append-then-error injections occur within the still-open transaction before its commit; they demonstrate rollback of the local transaction, not a committed transaction whose COMMIT acknowledgement is lost.

### Limits and remaining EC-06 proof
- The separate Company Factory test `test_successful_commit_with_lost_ack_retries_after_blueprint_supersession` characterizes the `company_factory.provision` operation and its own provisioning record/event. It must not be represented as a D02 typed receipt or as proof that the separate `registry.owner_write.*` event has stable retry identity or authoritative exact-event read-back.
- Positive tuple assertions verify the tested scope-key values, but this is not a complete negative parent/scope-confusion matrix for every resource type. The existing RegistryService parent checks and Company Factory approval-scope tests remain separate evidence and should not be conflated with exhaustive EC-06 scope validation.
- The focused workflow does not execute the PostgreSQL adapter's EC-06 producer paths, establish production composition, test process termination/restart after a committed-but-unacknowledged Owner write, or prove D02 typed receipts, exact-event read-back, transaction-owner binding or authoritative absence.
- The older `tests/test_registry_owner_write_atomicity.py` remains a single Group Owner-audit failure test; the three focused methods above provide broader eight-resource SQLite reference coverage but do not remove the listed adapter/production/D02 gaps.
- No update/transfer/merge/deletion/deactivation/read-list lifecycle coverage is inferred. No assignment or principal-identity reclassification is made. The distinction between platform LegalEntity records and actual legal incorporation remains unchanged.

**Disposition:** §82 records a positive, exact eight-resource SQLite reference-test result and its precise limits. It does not satisfy all D05 conditions, does not promote any EC-06 producer row to CONFORMANT, does not close D02 R1–R8, and does not accept W1. No runtime, test, schema, API, permission or event behavior changed in this documentation pass. W1/#521 remains OPEN / BLOCKING W2.
