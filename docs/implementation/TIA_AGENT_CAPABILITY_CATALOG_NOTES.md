# TIA Agent Capability Catalogue — Implementation Notes

**Status:** Declarative reference catalogue with unit tests; not deployed agents.

## Implemented

- Seven logical TIA role profiles are registered: Orchestrator, Request Manager, Discovery, Website Intelligence, Verification, Outreach and Commercial Analyst.
- Nine reusable skill definitions describe capabilities and evaluation signals.
- Each role records a mission, referenced skills, capability labels, prohibited actions, human approval gates, input contracts and output contracts.
- The catalogue validates unique role/skill identifiers, required fields, skill references and overlap between allowed and prohibited actions.
- Outreach explicitly prohibits dispatch without approval and offer acceptance; Commercial Analyst prohibits fabricated pricing and commercial commitment; Discovery prohibits treating search snippets as identity verification.
- The catalogue is immutable after construction and is provider/model neutral.

## Critical boundary

This is a declarative role/capability registry only. It does not instantiate autonomous agents, issue Foundation permission grants, provision identities, connect tools, select models, run prompts, or activate external providers. The capability labels are not executable tool permissions. Every future runtime action must still pass through the Foundation trusted identity and Business-scoped authorization boundary.

## Remaining work before a role can be enabled

1. Bind each role to an Owner-approved, versioned skill profile and evaluation dataset.
2. Map capability labels to actual adapter interfaces and explicit least-privilege Foundation grants.
3. Define validated task envelopes and structured output schemas for each handoff.
4. Implement model/tool execution policies, bounded budgets, retries, audit and cost metering.
5. Test each role against representative positive, negative, adversarial and ambiguous cases.
6. Complete operational runbooks and explicit acceptance before any production enablement.

**Acceptance boundary:** Passing catalogue tests verifies profile integrity only; it is not evidence of agent runtime or commercial operation.