# Online-First, Offline-Capable & Bidirectional Synchronization Direction

**Decision:** DEC-GROUP-014  
**Status:** Owner-approved architectural direction — documentation only  
**Scope:** Group Core, subsidiary workspaces, authorized human/AI workflows and shared services  
**Related architectures:** AD-003, AD-007, AD-009, AD-011, AD-018, AD-033, AD-034, AD-037, AD-038, AD-041 and AD-073

## 1. Decision

AI Group shall be online-first while remaining meaningfully offline-capable. Where a user or authorized agent works offline, the system should support safe access to permitted cached information and local preparation of work, then perform controlled bidirectional synchronization after connectivity returns.

Offline capability must not weaken identity, scope isolation, authorization, evidence provenance, approval gates, external-action controls or auditability.

## 2. Operating modes

- **Online:** full authorized cloud intelligence, external research, approved APIs/providers, shared workflows, notifications and scheduled operations.
- **Offline Read:** access only to locally cached records/reports that were previously authorized for that principal and remain within their cache/retention policy.
- **Offline Work:** prepare drafts, notes, task updates, analysis, emails, RFQs, documents and other queued work locally. Preserve author, local time, source, scope and pending state.
- **Offline Intelligence:** optional local model assistance for bounded tasks where the device/hardware and approved model allow it. Local inference is not assumed to match cloud capability or to have external access.
- **Reconnect & Reconcile:** bidirectional synchronization through controlled queues/outbox/inbox, idempotency, conflict detection, source/version comparison, authorization revalidation and auditable reconciliation.

## 3. Synchronization contract

Each offline-created or modified item must preserve:
- Stable object and event identifiers.
- Group/Company/Business/project scope.
- Principal, device/session provenance and local creation time.
- Server receipt/recorded time when synchronized.
- Schema/contract version and source revision.
- Idempotency key and causal/correlation references where applicable.
- Original payload and change history sufficient for conflict review.
- Authorization context at creation and revalidation result at synchronization.

The system must detect duplicate submissions, stale writes, concurrent updates, deleted/superseded sources, changed permissions and incompatible schema versions. Conflict resolution must be explicit and policy-driven; never silently overwrite material financial, legal, identity, ownership, contract, inventory, evidence or approval records.

## 4. External and sensitive actions

Offline-created external communications, RFQs, offers, contracts, legal filings, payments, transfers, commitments, provider changes and other controlled actions remain drafts or pending requests. Reconnection does not automatically send, sign, pay, submit or approve them. The system must revalidate identity, current scope, current permissions, relevant policy, deadlines, evidence and required approvals at the time of execution.

An approval made against stale facts or an expired authorization is not silently reused. The system must request renewed approval where the applicable policy requires it.

## 5. Security and continuity

- Encrypt locally cached sensitive data and protect device-local keys using approved platform capabilities.
- Minimize cache contents and enforce expiry, revocation and remote invalidation where technically available.
- Do not store reusable secrets, broad provider credentials or privileged keys in offline queues.
- Separate local device access from server-side authority; offline availability does not grant new permissions.
- Protect queued payloads against tampering, replay, duplication and cross-company scope substitution.
- Record sync failures, quarantines, retries, conflicts, operator actions and recovery outcomes.
- Provide bounded retry/backoff and dead-letter/quarantine handling; do not retry non-idempotent external actions blindly.
- Test device loss, clock drift, long offline intervals, revocation during outage, duplicate reconnect, partial sync and conflict recovery.

## 6. User experience and state clarity

Show whether information is cached, stale, locally modified, queued, synchronizing, synchronized, rejected, conflicted or awaiting approval. Do not display a local draft as a server-confirmed record or a queued action as completed. Provide clear conflict-resolution and retry outcomes.

## 7. Architecture reuse and boundaries

Reuse canonical identity, scope, event, workflow, records, audit, notification, observability and shared-service mechanisms. AD-037 consumes this direction for collaboration and workplace functions; it does not create a separate synchronization engine. Domain owners remain responsible for their records and conflict policy. No parallel database or universal “last write wins” mechanism is introduced.

## 8. Acceptance evidence

Before production reliance, test:
1. Offline read respects previously authorized scope and cache policy.
2. Offline work remains draft/pending until accepted by the server.
3. Reconnect synchronizes both directions with idempotency.
4. Conflicts preserve source history and cannot silently overwrite protected records.
5. Permission revocation and policy changes are revalidated on reconnect.
6. No queued external/financial/legal action executes without current authorization.
7. Duplicate/replayed events do not duplicate business effects.
8. Failed synchronization is visible, recoverable and auditable.
9. Cross-company data and credentials cannot leak through device cache or queues.
10. Backup/restore and device-loss behavior preserve required evidence without exposing unauthorized data.

## 9. Implementation status

This is an approved architectural direction only. It does not establish that offline mode, local model execution, encrypted device cache, bidirectional sync, conflict resolution, mobile clients or production recovery are implemented or tested. Delivery remains within W0–W7 and existing acceptance gates.
