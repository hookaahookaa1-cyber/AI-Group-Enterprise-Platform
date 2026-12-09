# W0 AD-014 — Unified Enterprise Configuration, Change & Release Management: source/test evidence

**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Inspection date:** 10 December 2026  
**Disposition:** PARTIALLY IMPLEMENTED — versioned contracts, catalog references and checksummed migration tooling exist; enterprise configuration inventory, deployment promotion and production release/rollback operations remain unproven.

## 1. Source evidence

| Source | Inspected behavior | Established | Not established |
|---|---|---|---|
| `src/ai_group_platform/contracts.py` (blob `4f60caa8bfaa5f7ea32cecb5af56e90efdd2e683`) | Immutable event contract with exact schema version, required/optional typed fields, bounded payload size and registry rejecting duplicate versions/unknown contracts. | Versioned event schema contracts and fail-closed payload validation. | Enterprise-wide configuration inventory, deployment configuration drift or signed release provenance. |
| `src/group_operating_systems/catalog/catalog.py` (blob `ed5074e58c0e75f8773acba25e1f79bd833607fb`) | Immutable department capability catalogue indexes service/task/prompt/tool/evaluation definitions by stable or exact-version keys and cross-validates references, policy ceilings and approval constraints. | Declarative exact-version capability references and catalog consistency validation. | Active deployment of every catalogue item or runtime release promotion. Foundation remains authority for identity, permissions, approvals and tool invocation. |
| `src/ai_group_platform/schema_migrations.py` (blob `ed9d1ebfe1387b5f52304037bde3e6a2eeb0ddb8`) | Provider-neutral migration port and SQLite reference runner; immutable ordered SQL bundles, checksums, migration history, preconditions/post-verification and one transaction per apply batch; refuses caller-owned active transaction. | Checksummed, ordered migration reference contract and rollback behavior. | Production migration orchestrator, deployment coordination or rollback across deployed services/stores. |
| `src/group_foundation/organization_schema_migrations.py` (blob `a76c148c5d7552cf529b334a01734cee781fed51`) | Versioned Foundation organization-registry schema migration baseline for Group/Company/Business/LegalEntity tables. | Domain-owned schema migration definitions and referential hierarchy constraints. | Complete Group configuration inventory or environment-specific drift/rollout process. |
| `tests/run_enterprise_department_acceptance.py` (blob `d59141a66988e59e3dbebf393be08abc900afb6e`) | Includes event, schema migration, repository concurrency, architecture-boundary and department catalogue tests. | Canonical regression inclusion is explicit. | A deployment release pipeline or production change-control evidence. |

## 2. Test evidence

| Test module | Current-main blob SHA | Coverage evidenced |
|---|---|---|
| `tests/test_platform_events.py` | `1179205dc6db73ea75131715114026f2b1051d38` | Exact event contract validation, idempotent publish and outbox event behavior. |
| `tests/test_platform_schema_migrations.py` | `6b2c0d5111fcad0908e770242f8e82e67ead6e18` | Ordered/idempotent migration apply, checksum/history checks, preconditions, post-verification and rollback failure cases. |
| `tests/test_department_capability_catalog.py` | `0b4e524e220ca370b9fa1828205049287112736d` | Exact-version service/task/prompt/tool/evaluation references, duplicate rejection, permission/effect/approval and dependency compatibility. |
| `tests/test_architecture_boundaries.py` | `64cbaf68a6b12af8b9d0520444cb3e12be05bf81` | AST-based provider/framework-neutrality and dependency-direction guards. |
| `tests/test_repository_concurrency_conformance.py` | `b439e68f8eacc6e746903deb31859cfd578897ee` | Selected repository optimistic concurrency and idempotency conformance under concurrent writers. |

## 3. Exact-head CI evidence

PR #1269 exact head `9ea278736c25380228e48977b652efb85196ac43` ran Final Enterprise Batch #3041 (run ID `48426280304`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The canonical D01–D09 runner includes event, schema migration, capability catalog, architecture-boundary and repository-concurrency modules. Project Activity Ledger run #8879 (run ID `48426280274`) also succeeded.

This is repository regression evidence, not deployment/release acceptance, signed build provenance or production rollback proof. The tested PR was documentation-only against the stated Main source baseline.

## 4. Gaps and acceptance boundary

1. **Configuration inventory:** no complete Group-wide inventory of application settings, feature flags, environment bindings, secrets references, service configuration and owner/source-of-truth was established.
2. **Drift management:** no complete environment-specific configuration drift detection, reconciliation or approved exception workflow is evidenced.
3. **Build/release provenance:** signed build artifacts, dependency/SBOM provenance, artifact promotion and immutable deployment attestations are not established by these source/test records.
4. **Promotion control:** no complete development/test/staging/production promotion workflow with separation of duties, approval, release windows and rollback authorization is evidenced.
5. **Migration operations:** SQLite migration runner is a reference implementation; it does not prove safe cross-service rollout, backward-compatible expand/contract migrations or production rollback across multiple stores.
6. **Operational release evidence:** no deployed service release history, production smoke/health verification, rollback drill or incident-linked release evaluation is established.

## 5. Dependency-safe next actions

- W0: map AD-014 requirements to existing schema/catalog/event versioning and identify missing configuration/release capabilities without creating duplicate registries.
- W1: retain identity, permission, audit append/ack and migration integrity requirements for privileged change operations.
- W6: define and prove configuration inventory/drift, signed artifact provenance, environment promotion, migration orchestration and rollback only under approved production/provider decisions.
- W7: obtain Owner acceptance from exact release, deployment, rollback and operational evidence.

**Safety boundary:** Documentation/source inspection only. No configuration, migration, CI workflow, permission, provider, credential, deployment or production behavior changed. No AD-014, W0 or W1 closure is claimed; W2 remains gated.
