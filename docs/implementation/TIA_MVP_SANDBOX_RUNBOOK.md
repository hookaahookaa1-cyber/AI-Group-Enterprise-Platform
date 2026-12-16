# TIA MVP — Synthetic Sandbox Runbook

**Status:** Developer/test harness; non-production.
**Purpose:** Run the existing end-to-end Crude Fish Oil reference journey as one repeatable command, without creating a second application runtime or duplicating business logic.

## Run

From the repository root, install the project and test extra in a local development environment:

```bash
python -m pip install -e ".[test]"
python scripts/run_tia_mvp_sandbox.py
```

The runner executes `tests/test_tia_request_to_report_acceptance.py` through Python's standard unittest discovery. It returns the test process exit code, so a failing acceptance test fails the command.

## What the scenario exercises

The existing deterministic acceptance test runs one connected journey:

1. Create a Buyer-First Crude Fish Oil request with the reference product requirements, target supplier countries, trial quantity and destination ports.
2. Move the request into discovery and ingest a synthetic supplier candidate through a fake discovery adapter.
3. Create the scoped counterparty and persist website-derived evidence through a fake website adapter.
4. Record a criterion-level verification assessment with its evidence reference and explicit corroboration limitation.
5. Create an RFQ draft and submit it to the local Foundation approval-request test double. It does not dispatch the RFQ.
6. Intake a synthetic offer, calculate landed-cost and gross-margin values from explicit test assumptions, and record a manual risk review.
7. Generate and retrieve the persisted report, then assert scope, provenance, open questions, audit actions and report content.

## Safety and interpretation

- The scenario uses synthetic values, an in-memory SQLite connection, a local test identity, and deterministic fake adapters.
- It does not start an HTTP server or background worker, call Gemini/Google or another model provider, browse supplier websites, query live registries, or transfer data externally.
- RFQ approval submission is a local test workflow only; no email, supplier contact, RFQ dispatch, offer acceptance, purchase, contract or binding commitment occurs.
- The supplier, evidence, offer, price, cost assumptions and margin are fixtures. They are not real companies, verified facts, live quotes, a commercial recommendation or evidence of an actual opportunity.
- SQLite here is a test adapter, not a production persistence decision.
- A passing run demonstrates the reference software path only. It does not close W0/W1, accept W2–W7, satisfy Issues #521/#455, or authorize production integration or launch.

## Existing implementation reused

The runner deliberately delegates to the existing `TIARequestToReportAcceptanceTests` scenario. It does not introduce another request/report API, repository, workflow engine, identity system, audit ledger or commercial rules implementation.
