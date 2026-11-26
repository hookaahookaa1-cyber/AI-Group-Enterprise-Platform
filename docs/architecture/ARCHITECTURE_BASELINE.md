# Architecture Baseline

## Architectural Scope

The platform is a multi-company / multi-business digital enterprise foundation. TIA is the first business activity to be implemented over shared group services.

## Approved Architecture Register

The approved architecture catalogue contains AD-001 through AD-073. This repository document is a navigation and implementation note; it does not replace the Architecture Master Register maintained in the TIA Project.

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
