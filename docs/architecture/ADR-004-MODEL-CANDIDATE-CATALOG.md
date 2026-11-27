# ADR-004: Evidence-backed model candidate catalogue

- **Status:** Implemented as a provider-neutral catalogue foundation; no model is activated by this decision.
- **Date:** 2026-11-27

## Context

The platform already stores versioned workload routing configurations. That store answers which configured target is assigned to a workload; it is not a research catalogue and must not be overloaded with provider facts.

## Decision

Maintain a separate SQLite-backed candidate catalogue. Each candidate revision records:
- provider and exact model identifier;
- tier and governance status (candidate, approved, retired);
- context window and per-million input/output prices;
- capabilities, rate-limit notes, privacy and regional notes;
- strengths and limitations;
- HTTPS source references and source verification timestamps;
- last verification timestamp.

Unknown facts remain null. A missing price, context limit, privacy term, or quota is never inferred as zero or unlimited. Revisions are append-only, writes use optimistic concurrency, and every revision is audited.

## Authority boundaries

- `candidate`, `approved`, and `retired` describe catalogue governance only.
- Catalogue approval does not enable a provider, configure a route, create credentials, authorize paid usage, approve data transfer, or grant tool access.
- Provider selection, paid spend ceilings, confidential-data eligibility, and production activation remain separate Owner decisions.
- Source URLs are evidence pointers; the catalogue does not independently certify the truth of provider claims.

## Consequences

The Owner interface can later display verified facts, unknown fields, source freshness, and candidate status without conflating research with runtime routing. A later integration step may expose this catalogue through authenticated Owner APIs.
