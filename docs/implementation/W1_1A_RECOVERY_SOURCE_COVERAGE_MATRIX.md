# W1 1A — Recovery Source Coverage Matrix

**Document type:** Bounded source-inspection and recovery-coverage assessment  
**Status:** Technical evidence / proposed mapping; not a policy disposition or production acceptance  
**Baseline:** `main` at `36bdb4f0b96047ed6d9772a9f54e807764546e8b` (2026-12-04; refreshed successor baseline)  
**Related:** [Independent Recovery Store Execution Plan](W1_1A_INDEPENDENT_RECOVERY_EXECUTION_PLAN.md), [W1 conformance matrix](W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md), [Foundation producer inventory](W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md)

> Scope is limited to the source files listed below and their directly inspected contracts. This is not a repository-wide producer census, policy decision, event-class approval, or assertion of complete runtime coverage.

## 1. Executive finding

The repository has three distinct audit-event models:

1. Foundation `AuditEvent`, appended through `RegistryRepository` and persisted by `SQLiteRegistryRepository`.
2. Group Tool `PreparedGroupToolAuditEvent`, appended to its own SQLite audit/outbox path and used by the current recovery-record factory.
3. Secret `SecretAccessAuditEvent`, emitted through the separate `SecretAuditPort` and currently backed by an in-memory reference sink.

The provider-neutral `AuditRecoverySource` contract and its signed recovery-record/package reference logic do not unify these models. In particular, `create_recovery_record` explicitly requires `PreparedGroupToolAuditEvent`. No inspected code establishes a Foundation-to-Group-Tool witness bridge or a secret-audit-to-recovery adapter.

Therefore, recovery coverage is currently demonstrated only for the Group Tool event shape at the reference-model level. Foundation and secret audit coverage remain unproven by this recovery-source path. Do not infer that their absence from a Group Tool recovery package means source loss: classify coverage as **UNKNOWN / NOT_PROVABLE** until an approved, complete source enumeration and explicit mapping exist.

## 2. Source-to-recovery matrix

| Source | Inspected contract / persistence | Recovery mapping evidenced | Unresolved gap / acceptance evidence |
|---|---|---|---|
| Foundation `AuditEvent` | `src/group_foundation/repository.py`: fields `event_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, `reason`, `occurred_at`, `correlation_id`. `RegistryRepository` exposes append and filtered list methods. | No adapter in the inspected recovery factory. | No explicit schema/event-class version, source-outbox identity, witness stream/epoch/sequence, receipt binding, stable cursor, snapshot token, high-water mark or completeness assertion in the inspected list contract. Requires a separately reviewed mapping and complete-enumeration design before coverage can be claimed. |
| Foundation SQLite audit persistence | `src/group_foundation/sqlite_repository.py`: writes the Foundation fields to `audit_events`; list applies optional correlation/resource filters and orders by `occurred_at, rowid`. The module describes itself as a SQLite persistence adapter, not a production database decision. | No inspected Foundation-to-`AuditRecoverySource` bridge. | Local persistence and ordered query results do not prove a pinned, complete cross-store snapshot. A future adapter must preserve event identity, source order, scope, correlation and outcomes while making completeness independently provable. |
| Group Tool `PreparedGroupToolAuditEvent` | `src/group_operating_systems/tools/audit.py`: immutable event envelope with sequence, event ID, principal/employee/task/correlation, Group/Company/Business scope, tool reference, idempotency key, payload digest, outcome, approval reference, occurrence time, previous/event hashes, schema version and stream ID. The SQLite sink maintains a separate event table and outbox; chain verification and head/hash-at-sequence helpers are present. | `src/group_operating_systems/tools/audit_recovery_source.py`: `create_recovery_record` accepts this exact type and serializes its canonical prepared event. Recovery records bind source/scope/stream/epoch/sequence/event/hash and optional witness receipt metadata. | This is the only one of the three inspected event shapes consumed by the current recovery factory. The sink and factory are reference components; the provider port is not a deployed independent durable adapter. Production administration, checkpoint custody and cross-store restore remain unproven. |
| Group Tool recovery package | `AuditRecoverySource` defines put/read/read-by-event/list/manifest/export operations. Reference records, signed manifests, receipts and checkpoints bind ordered records, roots, terminal hashes and checkpoint lineage. | Recovery-package verification and conformance tests exercise integrity, signatures, identity and completeness for Group Tool-shaped records. | A signed model/test result does not prove physical durability, independent administration, production key custody, retention or operational restore. The adapter-neutral contract still needs implementation against an independently administered store and independent read-back evidence. |
| Secret `SecretAccessAuditEvent` | `src/group_foundation/secrets.py`: fields `actor_id`, `secret_id`, `scope_key`, `action`, `outcome`, optional `version_id`, `occurred_at`. Separate `SecretAuditPort`; `InMemorySecretAuditStore` stores metadata-only events. The module explicitly describes its adapters/policy as in-memory references for tests/development. | No inspected conversion into Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, or `RecoveryRecord`. | Requires an explicit policy decision on whether it is an independent recoverable stream or mapped into a governed common envelope. Preserve metadata minimization; never include secret bytes. Production durability and recovery coverage are not established. |

## 3. Evidence boundaries and non-equivalences

- Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, and `SecretAccessAuditEvent` are separate models with separate persistence/audit interfaces.
- The Group Tool event hash chain and witness/recovery records do not, by themselves, witness Foundation repository events or secret-access events.
- Foundation SQLite ordering by `occurred_at, rowid` is a query ordering rule, not a stable snapshot or completeness proof.
- A Foundation `append_audit` success is not evidence of a corresponding Group Tool witness receipt or independent recovery-store acknowledgement.
- A secret audit event in the in-memory sink is not durable evidence across process restart.
- A signed recovery receipt or manifest is evidence produced under its signing/trust assumptions; it is not independent proof of physical storage durability or separation of administrators.
- No source reviewed here proves that every producer, action, denial, failure or mutation is captured. The mapping must remain bounded to inspected call sites and source files.

## 4. Proposed next technical work (no Owner decision required yet)

1. Complete a bounded producer inventory for each source model, including concrete call sites and outcome variants; label the inventory scope and search method.
2. For Foundation, design (but do not activate) a versioned, snapshot-pinned enumeration contract with cursor, stable high-water evidence, scope filters and explicit completeness result. Define how concurrent appends and retries affect the snapshot.
3. For secrets, document the policy alternatives and data-minimized mapping requirements; do not silently merge the model into Foundation or Group Tool.
4. Extend the adapter-neutral acceptance specification with source-specific conformance cases: identity mapping, duplicate/replay, immutable conflict, partial enumeration, concurrent append, scope isolation, outage/unknown outcome and independent read-back.
5. Keep the current Group Tool recovery conformance suite as the existing baseline; add tests only for newly identified uncovered hypotheses rather than duplicating existing reference tests.
6. Preserve `UNKNOWN / NOT_PROVABLE` whenever the source cannot prove enumeration completeness or independent receipt. Quarantine conflicting identity/hash/scope evidence.

## 5. Decision and authority boundaries

This matrix makes no decision about event taxonomy, mandatory witness coverage, retention, legal hold, record classification, provider, cost, key custody, production permissions, restore authorization or deployment.

- D05: policy disposition for source inclusion, class/control purpose and retention objectives.
- D02: technical source mapping, schema/API proposal, adapter and conformance evidence.
- D01: operational handling, monitoring, backup/restore procedures and incident workflow.
- D04: records lifecycle consultation.
- Architecture/Security: trust boundaries, identity separation, key custody and threat/failure-domain review.
- AD-040: independent assurance, separate from implementation authorship.
- Owner/CEO: reserved provider/cost, policy/risk, production permission and restore/cutover decisions when an actual decision trigger is reached.

## 6. Exit criteria before coverage can be asserted

- [ ] Each in-scope source model has an approved inclusion/exclusion disposition and authoritative producer inventory.
- [ ] Each included source has a stable identity and versioned mapping that preserves scope, outcome and correlation without leaking sensitive payloads.
- [ ] Source enumeration is snapshot-pinned and proves completeness with explicit high-water/cursor semantics.
- [ ] Independent recovery write/read acknowledgement and immutable-conflict behavior are demonstrated for each included source.
- [ ] Checkpoint and signing-key trust are independently administered and anti-rollback protected.
- [ ] Restore tests cover all declared stores and cross-store consistency; unknown/incomplete evidence fails closed.
- [ ] Retention, backup, deletion/legal-hold and restore policy is approved and operationally evidenced.
- [ ] AD-040 independent assurance and applicable Owner/CEO reserved approvals are completed.

Until those criteria are met, this document is a bounded engineering map only. It does not close W1/Issue #521, Phase 6/Issue #455, establish production readiness, or authorize TIA production activation.


## 7. Read-only loader and secret-audit design update (2026-12-04)

- PR #865 adds a read-only Foundation reconciliation helper, but it compares caller-supplied Foundation events and witness observations. It does not obtain or independently prove complete source/witness enumeration.
- PR #866 adds a manifest-pinned read-only reader for Group Tool witness history. The caller supplies the trusted checkpoint; the provider port remains abstract.
- PR #867 adds a manifest-pinned read-only recovery package loader for the Group Tool recovery-source port. It validates the exact requested manifest, scope, ordered pages, cursor advancement, terminal range and signed package against caller-supplied checkpoint/public key. It does not establish durable storage, provider independence or trust bootstrap.
- PR #868 adds a design proposal for the separate SecretAccessAuditEvent stream: stable event identity, stream/sequence, pinned enumeration, explicit completeness and fail-closed reconciliation. No secret event ID, sequence, read API, snapshot contract or durable provider is implemented by that documentation proposal.
- Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent and SecretAccessAuditEvent remain distinct. No bridge, shared schema, or cross-source coverage is evidenced. The current recovery-source factory still consumes Group Tool events only.
- Coverage for Foundation and Secret events through the Group Tool recovery path remains **UNKNOWN / NOT_PROVABLE**, not a confirmed source-loss finding. The new loaders/reconciler are read-only and caller/provider-bound; they do not make the underlying enumerations complete by themselves.
- EC-12 remains **PROPOSED — D05 DISPOSITION PENDING** in the event-class matrix. The new Secret audit contract is an engineering proposal, not policy approval, class approval or production authorization.

