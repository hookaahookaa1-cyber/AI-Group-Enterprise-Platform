# Architecture Baseline

## Architectural Scope

AI Group is designed as one Holding-level institutional operating system with one Group Core serving multiple subsidiary Companies and diverse Businesses. Each Company retains its own legal identity where applicable, workspace, data, permissions, budgets and operating records; shared Group intelligence and services do not collapse those boundaries. TIA is the first business activity to be implemented over shared Group services.

## Approved Architecture Register

The approved architecture catalogue contains AD-001 through AD-073. This repository document is a navigation and implementation note; it does not replace the Architecture Master Register maintained in the TIA Project. AD-037's recovered and Owner-approved specification is `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md` (DEC-GROUP-009).

## Implementation Principles

- Holding Foundation before business-specific systems.
- Shared services with strict company/business data and permission boundaries.
- Provider/model agnostic adapters.
- API, messaging and event-driven integration as appropriate.
- Unique event identifiers, correlation, idempotency, bounded retries and dead-letter handling.
- Auditability, evidence provenance, monitoring, backup and recovery.
- Telegram remains an interaction adapter only.

## Open Technical Decisions

Hosting, database, queue, object storage, AI providers/models, search providers and browser runtime remain open until evaluated against current limits, cost, privacy, portability and operational needs. No provider is selected by this document.


## AD-037 approved scope
AD-037 is the Group-wide internal collaboration experience and coordination layer. It reuses canonical identity/access, task/workflow, meeting, knowledge, document/records, event/notification, analytics and shared-service domains; it does not create parallel systems of record. See the canonical AD-037 specification and DEC-GROUP-009. Approval does not assert implementation or production readiness.


## Group structure and shared intelligence — DEC-GROUP-005 / DEC-GROUP-013
AI Group is one Holding with multiple subsidiary Companies/Businesses, not a federation of independent Holding companies. The Group Core provides reusable institutional capabilities and knowledge; versioned Industry/Commodity Specialist Packs extend domain-specific knowledge and workflows; Company Factory selects and configures the relevant capabilities for each approved Company operating model. Funding & Capital Access Intelligence is a shared Group capability documented at `docs/architecture/FUNDING_AND_CAPITAL_ACCESS_INTELLIGENCE.md`, reusing AD-018/019/029/030/050/059/060/066/072. These are approved design directions, not implementation or production-readiness claims.


## Online-first, offline-capable operation — DEC-GROUP-014
The platform must support authorized offline read and draft work, optional bounded local intelligence, and controlled bidirectional synchronization after reconnect. Conflict handling, provenance, idempotency, current authorization revalidation and pending-only treatment of external/legal/financial actions are required. Canonical design: `docs/architecture/ONLINE_FIRST_OFFLINE_CAPABLE_BIDIRECTIONAL_SYNC.md`. This is an approved direction, not evidence of an implemented offline client or synchronization runtime.
