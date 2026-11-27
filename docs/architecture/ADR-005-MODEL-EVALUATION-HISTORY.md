# ADR-005: Persist model evaluation history

- **Status:** Implemented as a provider-neutral persistence and Owner-read API foundation.
- **Date:** 2026-11-27

## Context

The synthetic evaluation runner produces structured reports but previously did not retain a durable history. A dashboard needs comparable results over time, with dataset and candidate identity preserved.

## Decision

Persist each completed `ModelEvaluationReport` in an append-only SQLite archive. Preserve decimal metrics as decimal strings, case-level acceptance and failed checks, token counts, latency, and estimated cost. Support filtered history by provider, model, and dataset version. Duplicate evaluation IDs are rejected.

Expose history through an opt-in, read-only API service that authorizes the verified Owner principal. The API returns summary and case-level operational metrics, but not raw benchmark input payloads.

## Boundaries

- The store archives injected evaluation observations; it does not call a provider or claim independent truth verification.
- Only explicitly synthetic benchmark datasets are supported by the existing evaluation runner.
- Reading reports does not approve a model, change routing, activate credentials, authorize spend, or authorize confidential-data transfer.
- Routes remain unmounted unless an Owner-authorized service and Foundation identity boundary are explicitly injected.

## Consequences

The Owner Dashboard can compare model quality, latency, token use, and estimated cost over time while retaining dataset version provenance. Future work can add controlled benchmark scheduling and source-backed candidate recommendations.
