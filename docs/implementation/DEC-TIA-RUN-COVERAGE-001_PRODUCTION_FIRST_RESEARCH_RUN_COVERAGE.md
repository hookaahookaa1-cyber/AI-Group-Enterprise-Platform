# DEC-TIA-RUN-COVERAGE-001 — Production-First Research Run Coverage

**Decision date:** 29 December 2026  
**Authority:** Explicit Owner direction in the TIA project conversation  
**Status:** Approved — implementation under delegated execution  
**Scope:** TIA Research Desk run-coverage metadata and exact incomplete-query subset retry

## Decision

Apply the already-approved Group-wide **production-first, outcome-led and risk-proportionate** execution policy to Research Run Coverage. The objective is a working TIA trade-research desk that can resume incomplete research efficiently, preserve successful work, reduce duplicate provider usage and support measurable commercial operation. Confidentiality controls must be proportionate to actual risk and must not become an independent architecture project or block useful production progress.

This decision supplements DEC-AUTH-003, DEC-TIA-PROD-2027-001, DEC-PROGRAM-001 and DEC-BASE-002. It does not replace the Group's foundational identity, authorization, audit or tenant-scope invariants.

## Approved data and operating posture

1. Implement a minimal durable `TIAResearchRunCoverage` record. It is an operational execution ledger, not a Research Lead archive, Counterparty Registry, evidence repository or commercial offer store.
2. Persist only what is needed to identify a run and prove retry eligibility: immutable run identity; Group/Company/Business/TradeRequest scope and request version; plan and payload digests; provider/service/version; disclosure and usage references; planned/attempted/completed/incomplete/not-started query IDs; bounded outcome/reason codes; idempotency digest; timestamps and record version.
3. Do not persist raw query text, provider request/response bodies, snippets/highlights, result titles/URLs, credentials, secrets, personal data or copied commercial evidence in this record.
4. Keep exact TradeRequest and per-run coverage records under their originating Business scope for ordinary business access. This is a continuation of the existing tenant boundary, not a new isolation subsystem.
5. Permit authorized Group-level operational roles and shared platform services to use the minimum run metadata necessary for platform operation, troubleshooting, reliability, quota/cost measurement, coverage analytics and product improvement. Permit cross-Business use of aggregated/de-identified operational metrics where the underlying TradeRequest content and per-run commercial context are not exposed. Do not require a separate Owner decision for each routine operational metric.
6. Where a shared Group operator needs to troubleshoot a specific run, access is through existing authenticated Group operational authority and audit; do not invent a second human reviewer, committee or bespoke cross-company approval workflow.
7. Keep Research Lead content and supplier/commercial evidence outside this record. A public search result does not become verified supplier capability, stock, offer or commercial fact by being associated with a run.
8. Use existing lifecycle and legal-hold controls where they exist. Do not invent a numeric retention period or indefinite retention promise in this decision. The absence of a new numeric TTL must not block implementation of the minimal operational ledger; lifecycle hooks and a replaceable retention-policy seam must be included, and a later approved policy can configure expiry/deletion without redesigning the record.
9. Provider/source terms remain applicable to data actually sent to or obtained from each provider/source. This decision does not authorize new provider data transfer, account activation, paid usage or supplier communication. Previously approved provider choices/terms remain subject to their exact service scope and operational controls.

## Required runtime invariants

- Run identity is immutable; each retry creates a new run linked to the exact prior run.
- The server, not the client, establishes the previous run's exact incomplete query IDs and verifies the current request version, plan digest and payload binding.
- Only definitively incomplete IDs may be selected for exact subset retry. Completed, not-started, unknown or ambiguous IDs are not retryable.
- Ambiguous timeouts/outcomes remain unresolved and must not be automatically replayed.
- A subset retry has its own disclosure, idempotency identity, usage reservation and provider receipt verification.
- Preserve primary-provider successes; never replay them in a full fallback request.
- Failure/unavailability of the coverage store must not suppress successful immediate discovery results. It must block cross-request subset retry when exact eligibility cannot be proven.
- Store usage/cost references only; the Group usage ledger remains authoritative for usage and cost evidence.
- Do not widen end-user Business permissions merely to enable shared operational analytics. Use the existing authorized Group operations boundary.

## Execution authority and boundaries

The Owner has approved the direction and the assistant is delegated to complete routine architecture, implementation, tests, documentation and eligible merges. No separate independent human reviewer is required under DEC-AUTH-005. Branch protection and required CI remain binding; no self-approval or bypass.

This decision does not authorize production deployment/cutover, paid provider usage, billing activation, new credentials, provider activation, external data transfer beyond existing approvals, supplier/customer communication, legal/financial commitments or changes to Owner-reserved gates. It does authorize bounded implementation and testing of the metadata ledger and exact subset retry under existing trusted application and database composition boundaries.

## Success measures

- Exact subset retry executes only server-proven incomplete cells.
- Completed cells are never repeated; primary partial successes are retained.
- Provider usage and duplicate-cost reduction are measurable from Group usage evidence.
- Immediate discovery remains productive when persistence is unavailable.
- Run coverage and aggregate operational metrics are usable by authorized shared Group operations without exposing another Business's TradeRequest content.
- No new bespoke confidentiality subsystem or routine human approval dependency is introduced.
