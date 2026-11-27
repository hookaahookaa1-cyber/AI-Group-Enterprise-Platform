# Phase 3 Delivery Plan & Modularity Refactoring Register

**Owner authorization:** Phase 2 closure and Phase 3 start approved on 2026-11-27.  
**Current delivery status:** Phase 3 active; delivery plan only.  
**Operating constraint:** Zero-cost, provider-neutral, no production deployment or external commitments.

## 1. Phase 2 gate closure record

The Owner accepted Phase 2 — Core Platform Services on 2026-11-27 and authorized Phase 3. The verified Phase 2 reference implementation evidence remains:
- PRs #63–#69 merged.
- Latest integrated code CI run 45944547535: 256 tests passed, 0 failures/errors.
- Docs-only main CI run 45944696023 passed.
- Phase 2 implementation commit: 31a66b3e73b819a33c2edf5de44ea5829f204ab6.

This closes the provider-neutral reference implementation gate only. It does not represent production readiness or authorize infrastructure/provider selection, spending, hosting, or deployment.

## 2. Phase 3 objective

Build the shared Group Operating Systems as reusable capabilities for AI Group activities. TIA consumes these shared capabilities; it is not the owner of Group-wide organization, workforce, governance, finance, or knowledge records.

## 3. Existing implementation inventory

The repository already contains a Foundation implementation for group/company/business registry, organizational records, workforce identities, assignments, permissions, governance, evidence and persistence. Phase 3 must extend these capabilities rather than create duplicate competing registries.

Existing reference implementation packages:
- `src/group_foundation`: shared domain and application foundation.
- `src/ai_group_platform`: provider-neutral event, scheduling, runtime and health primitives.
- `docs/governance`: organization, authority and source reconciliation baselines.

Important implementation debt to address incrementally:
- `src/group_foundation/application.py` and `src/group_foundation/services.py` are large mixed-responsibility modules.
- `src/group_foundation/sqlite_repository.py` contains broad persistence responsibilities.
- `src/group_foundation/trusted_identity.py` combines identity boundary and session/binding adapters.
- `src/ai_group_platform/runtime.py` is a composition root and must remain composition-only as capabilities grow.

These files are not to be split by a risky wholesale rewrite. Each extraction must preserve public behavior, use compatibility re-exports where needed, have focused regression tests, and ship in a small PR.

## 4. Delivery sequence

### Slice 3.1 — Registry & Organization
- Confirm the existing Group / Company / Business / Legal Entity distinctions and registry invariants.
- Add clear module-facing application/query contracts without duplicating persistence or bypassing Foundation authorization.
- Keep organizational departments, employees, roles, assignments, reporting relationships and identity status as separate records.
- Preserve planned-versus-active status; never imply a legal entity or deployed agent exists from a plan record.

### Slice 3.2 — Workforce
- Build lifecycle and assignment use cases on the existing identity/assignment foundation.
- Separate employee profile, job role, department, assignment, identity and access grants.
- Enforce scoped active assignment and permissions at operation boundaries.

### Slice 3.3 — Task & Workflow
- Add task lifecycle, assignment, review and execution tracking.
- Reuse Phase 2 event/idempotency primitives and Foundation approval references.
- Task completion must not imply commercial or financial approval.

### Slice 3.4 — Governance Integration
- Provide policy, decision, approval and audit references to operating workflows.
- Keep Owner-reserved decisions and separation of duties enforced.
- Never infer approval from task status, role title or message text.

### Slice 3.5 — Knowledge & Records
- Add metadata, provenance, version and access references.
- Reuse evidence registry abstractions; do not claim production document storage or malware scanning.

### Slice 3.6 — Finance & Commitments
- Add budget/cost/commitment tracking and approval references only.
- No payment execution, provider billing, real funding or financial commitment without separate explicit authorization.

### Slice 3.7 — Executive & Mobile Operations
- Provide mobile-first summaries and command intake.
- Telegram remains an interface/notification adapter, not a system of record.
- Commands require trusted identity, exact scope and authorization.

### Slice 3.8 — Integration & Gate
- Cross-module contract tests, business isolation checks, architecture checks, recovery and audit scenarios.
- Record implementation evidence, known limitations and Owner acceptance.

## 5. Code modularity standards

- Prefer a modular monolith with independently testable packages; no microservices unless evidence warrants them.
- Keep modules cohesive and files focused; no catch-all modules or giant "all systems" files.
- Each module exposes a small public application interface; internals remain private.
- Domain logic must not import persistence, web frameworks, Telegram, AI providers or hosting SDKs.
- Persistence adapters implement interfaces and cannot become the business rule layer.
- Modules must not read or write another module's private tables.
- Use explicit events for justified asynchronous integration; avoid event-driven complexity for simple in-process calls.
- Shared Foundation remains small and generic; business-specific workflows belong to their own module.
- Keep compatibility re-exports during incremental refactors to avoid unnecessary breaking changes.
- PRs must represent one cohesive module or extraction; review/test that slice and its relevant contracts.

## 6. Refactoring priority

1. Extract registry use cases from the broad Foundation application facade into cohesive application modules while retaining the facade as a compatibility/composition layer.
2. Split service implementations by capability (registry, access, identity lifecycle, governance) without changing behavior.
3. Split SQLite persistence by aggregate/repository responsibility while preserving transaction boundaries and migrations.
4. Split trusted identity verification, binding storage and session lifecycle into separate modules.
5. Add architecture tests for forbidden dependency direction, public API boundaries and accidental cross-module persistence access.

Order may change only when dependency evidence requires it. Do not perform all extractions in one PR.

## 7. Acceptance criteria per slice

- Explicit responsibility, owner module and public interface.
- Existing data ownership and authorization preserved.
- Business-scope isolation and fail-closed behavior tested.
- Focused unit tests and relevant integration tests pass in PR CI.
- Existing public API compatibility retained unless a separately documented migration is approved.
- Documentation distinguishes implemented behavior from design and deferred production work.
- No paid services, provider selection, production deployment or external commitments.

## 8. Non-goals

No one-agent-per-department implementation, no extra central employee/department, no standalone TIA Business Lead, no separate Contract & Entity Intelligence Agent, no automatic legal incorporation, no principal trading, no production hosting, no paid subscriptions, no external provider activation, and no regulated financial or commercial actions.

---
This plan is a delivery control document, not evidence that every Phase 3 module is already implemented.
