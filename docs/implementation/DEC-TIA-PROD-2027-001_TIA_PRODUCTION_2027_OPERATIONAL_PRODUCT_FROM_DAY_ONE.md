# DEC-TIA-PROD-2027-001 — TIA Production 2027: Operational Product from Day One

- **Status:** APPROVED — explicit Owner direction, 26 December 2026
- **Effective:** Immediately
- **Scope:** TIA product engineering and its required AI Group integrations; non-production and free-tier operational validation, subject to the boundaries below.

## 1. Decision

From this decision onward, TIA is to be built as the actual operational product, not as a disposable prototype, mock-only implementation, or theoretical architecture exercise. The team shall pursue a production-intended implementation from day one and validate it through real application runtime, real APIs, real PostgreSQL services where available, real workers/orchestration, real browser workflows, and real read-only public-source retrieval.

The immediate objective is to reduce avoidable restrictions that have prevented meaningful end-to-end observation of TIA working with the AI Group platform. Where safe and technically available, use the existing free-tier capacity and no-cost public services now, observe their real runtime behavior and limits, and fix problems in the real integrated system.

The Owner states that TIA currently has no customers or customer data to protect. This is the current project context for selecting the development posture; it is not a claim that the platform contains no configuration, credentials, internal records, test data, or other protected information.

## 2. Provider independence is mandatory

This decision relies on and operationalizes DEC-ARCH-002. TIA and shared AI Group capabilities must remain provider-agnostic and dynamically configurable:

- Business/domain logic depends on platform-owned contracts, not provider SDKs or proprietary behavior.
- Each provider is integrated behind a versioned adapter implementing the relevant contract.
- Provider selection, role assignment, capability routing and plan/tier changes are configuration/policy driven where the capability permits.
- Capability discovery, health/readiness, conformance tests, observability, graceful degradation and controlled switching/rollback are explicit.
- Data and operational records must be portable. Provider replacement may require a new adapter, data export/import, migration or compatibility work, but must not require rewriting TIA business logic.
- Free-tier constraints are runtime capacity facts, not architectural assumptions or reasons to hard-code a provider.

Supabase, Neon, Gemini or any other provider is not made the universal or permanent provider by this decision. Existing scoped provider decisions remain scoped. In particular, this decision does not silently approve a Supabase/Neon production primary/DR topology.

## 3. Immediate operating posture

The following work is authorized within the existing engineering delegation and repository protections:

1. Run the real TIA application/API and integrated Group capabilities in isolated development or pre-production environments.
2. Connect and exercise existing free-tier hosted services when access is already authorized and doing so does not create paid usage or alter protected production resources.
3. Retrieve and inspect genuinely public information using read-only access, including public company websites, public directories, official registers and public government/trade sources. Persist source provenance and retrieval evidence in the appropriate non-production records.
4. Exercise real browser workflows with Playwright against the actual running application and backend. Retain deterministic fixture tests as a separate regression layer; do not mistake fixture-intercepted tests for live integration evidence.
5. Run integrated end-to-end flows across TIA, AI Group, PostgreSQL, workers, adapters, public research and the user interface; capture runtime errors, logs, traces and evidence, then fix the underlying implementation.
6. Prefer free/no-cost services and existing account capacity. Record actual quotas, rate limits, suspension behavior and service limitations as operational facts. Do not introduce paid use, billing, subscriptions or commitments without Owner approval.
7. Use synthetic/internal test records and public external-source information for these tests. Do not send credentials, secrets, customer data, confidential internal records or privileged content to public providers or websites.

## 4. Safety and authority boundaries that remain in force

This decision is not blanket authorization to bypass existing security, governance or production gates. The following remain in force:

- Public retrieval is read-only. No supplier outreach, messages, calls, RFQ dispatch, account creation, form submission, purchases or other external side effects without the required Owner authorization.
- Public URL access must retain bounded destination controls: HTTPS policy as applicable, redirect validation, private/loopback/link-local/metadata address blocking, response-size and content-type limits, timeouts, rate limits, task budgets, and protection against SSRF and secret exfiltration.
- Source terms, provenance, classification, authorization and evidence verification remain required. Public availability alone does not establish permission to reuse, transfer or process content.
- No credentials or secrets may be exposed in logs, prompts, browser pages, test artifacts or external requests.
- No paid provider, paid tier, subscription, billing activation or financial commitment without Owner approval.
- No production data migration, production write, deployment, cutover, activation, failover/promotion or change to protected hosted resources merely by virtue of this decision.
- W0/W1, DB2-L, D03, TIA Production and other applicable acceptance/security/authorization gates remain authoritative. This decision changes the engineering posture; it does not mark those gates accepted or waive their controls.
- Any later introduction of customer, personal, confidential, regulated or otherwise protected data requires the applicable classification, authorization, privacy, retention and security controls before use.

## 5. Acceptance standard

A capability is not considered integrated merely because an adapter, interface, mock, design document or account exists. Evidence must show, as applicable:

- the actual provider/service was reached;
- the real application path invoked it through the intended adapter and policy;
- inputs, outputs, provenance, errors and operational status were captured;
- persistence and read-back were verified where applicable;
- Playwright exercised the real running application and did not silently replace the relevant backend call with a fixture;
- failure, timeout, quota exhaustion and provider unavailability behave safely;
- switching or replacing a provider preserves platform contracts and business behavior.

Report separately what is fixture-tested, locally integrated, hosted non-production, publicly connected, and formally production-accepted. Never claim production readiness or activation from a successful development smoke test.

## 6. Relationship to prior decisions

This decision operationalizes DEC-ARCH-002 (provider-agnostic, pluggable and replaceable architecture) and DEC-PROGRAM-001 (parallel AI Group/TIA delivery). It supersedes only the former mock/manual-only development posture to the extent that posture prevented the bounded real integrations expressly authorized here. It does not supersede DEC-BASE-006, DEC-BASE-007, DEC-EXEC-001, DEC-TIA-WPA-002, W0-W7, or any more specific security, authorization, source-policy, data-governance or production acceptance decision.

## 7. Execution direction

The delegated technical lead shall maintain a consolidated inventory of free/no-cost production-intended components, current real integrations, missing adapters, live integration evidence and remaining blockers. Work should be batched into meaningful end-to-end increments rather than fragmented micro-tests. The existing open implementation work may continue in parallel, but new persistent features must use the approved PostgreSQL contracts and provider-neutral seams.

**Owner direction:** Build the real TIA product now, exercise it with real permitted services and public information, and let observed runtime evidence—not avoidable mock-only caution—drive engineering corrections, while preserving the explicit boundaries above.
