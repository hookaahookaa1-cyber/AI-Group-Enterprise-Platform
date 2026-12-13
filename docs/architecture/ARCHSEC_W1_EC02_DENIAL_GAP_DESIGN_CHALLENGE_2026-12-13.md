# Internal Architecture/Security challenge — D01 EC-02 denied-event gap design

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — design direction only  
**Related:** D01-W1-EC02-004; D02-W1-EC02-005; D04-W1-EC02-003; W1 D05 EC-02 matrix

## Findings

1. The current Foundation audit append and Platform Incident Registry/outbox share the same SQLite connection in the reference runtime. That does not prove independent durability for a gap record.
2. Current incident and notification persistence primitives are low-level. Trusted application services do not expose create/open operations; direct calls from the authorization denial helper would bypass the intended application boundary.
3. The existing incident and event envelope contracts require Business scope. FND-003 is a missing-Business outcome and cannot be represented with a fabricated Business ID. A system-level unresolved-target scope is required.
4. The raw-actor compatibility entry point cannot be promoted into a trusted incident actor. The future gap record must be emitted by an authenticated system/source identity.
5. The SLA breach incident handler is source-specific and cannot be repurposed for authorization audit append failures.
6. Option A (extend existing trusted incident/application boundaries) is the least complex logical direction, provided it adds exact system/unresolved scope, same-source identity idempotency and a separately verified storage binding. Do not create a parallel exception queue.
7. A local notification is not external delivery; incident creation, inbox creation, external delivery and human acknowledgement remain separate evidence.
8. D02-W1-EC02-005 supplies one-event-ID/no-retry semantics for the synchronous EC-02 source, but it does not supply a durable gap store or cross-restart recovery.
9. D05 system-scope capability/permission treatment and D04 gap-record metadata/lifecycle are not approved yet. No permission ID, role queue, retention value, provider or physical failure-domain topology may be inferred.
10. The original DENIED / NOT_FOUND result must remain the primary caller-visible result even when both audit append and gap-record handoff are unavailable.

## Disposition

The D01-W1-EC02-004 logical design direction is REVIEWED-WITH-CONDITIONS. Before implementation, require D05/D04 decisions, an authenticated system/source identity, an exact system-scope Operations authorization boundary, a separately verified failure domain, same-identity conflict/read-back semantics and consolidated fault-injection tests.

This is an internal departmental challenge, not independent assurance or production acceptance. D01 gap visibility remains OPEN; W1 remains OPEN.
