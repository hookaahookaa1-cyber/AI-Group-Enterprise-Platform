# Internal Architecture/Security challenge — EC-02 authorization audit envelope validator

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — bounded source implementation only  
**Related:** D04-W1-EC02-003; D02-W1-EC02-005; W1 D05 EC-02 11-row closure matrix

## Findings

1. The validator belongs in the shared EC-02 authorization source path, before the repository adapter. It must not be added as a global AuditEvent constraint because other producers have distinct field contracts.
2. Event identity must remain branch prefix plus UUID only. No actor, permission, resource, scope or correlation input may be embedded in event IDs.
3. The exact `resource_type` and `scope_key` relationship must be checked. A Business, Company or Group scope key must be derived from the same resource type and resource ID; caller-supplied alternate strings are rejected.
4. The permission ID must use the existing D04 grammar. Actor/resource/correlation fields need explicit UTF-8 byte limits and control/whitespace rejection; reason must be closed and bounded; timestamp must be timezone-aware UTC.
5. The validator must run before `append_audit_once`. Invalid data must never reach an adapter. It must not log raw identifiers or exception messages.
6. Allowed authorization must fail closed on invalid event metadata. Denied/not-found outcomes must preserve the original denial and use only the existing payload-free diagnostic.
7. The same validator applies to the direct Foundation path and the bounded TIA existing-Business path because both enter the same source producer. It does not prove the 38 injected authorizer bindings or six injected AccessController bindings.
8. SQLite and PostgreSQL remain distinct adapter evidence. A successful SQLite result cannot be used to accept PostgreSQL, other repositories or production composition.
9. R1 is bounded to one event ID per evaluation with no automatic retry/replay. This does not provide durable recovery after process restart. R8 remains open for unbound injected callers and other producers.
10. D01's durable denied-event gap path is still absent; no incident, outbox, witness or notification delivery is claimed.

## Disposition

The EC-02 envelope validator and its focused regression tests are REVIEWED-WITH-CONDITIONS for the named source paths. Before merge, require exact-head tests proving pre-adapter rejection, denial preservation, allowed fail-closed behavior and no raw metadata leakage. This internal challenge is not independent certification and does not accept any D05 row or W1 gate.
