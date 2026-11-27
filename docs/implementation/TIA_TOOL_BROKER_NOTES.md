# TIA Tool Broker — Implementation Notes

**Status:** Per-call broker contract with deterministic tests; no live tool adapters are configured.

## Implemented

- ToolSpec declares a tool ID, required role capability, input/output contract identifiers, side-effect class and human-approval requirement.
- ToolRegistry rejects duplicate tool identifiers and provides immutable lookup.
- ToolBroker checks the exact task-scoped capability and requires a Foundation-backed per-call authorizer before every invocation; the authorizer obtains a fresh workload credential and rechecks the current identity, role, scope and permission grant before the adapter is called.
- The broker refuses to initialize without a per-call capability authorizer; cached task capabilities alone are not sufficient to invoke a tool.
- Tool payloads must be JSON-compatible; adapter results must match the registered tool ID and output contract.
- Internal-write and external-side-effect tools require an audit sink that records a payload-free start and completion/failure event with a SHA-256 payload digest.
- External side effects require an approval verifier. Approval verification binds the approval reference to task ID, tool/action ID, exact Group/Company/Business scope and canonical payload digest, preventing changed message content from reusing an earlier approval.
- The Outreach role now distinguishes the prohibited unapproved-send action from a capability for sending only after approval. The broker still blocks dispatch if approval verification is absent or fails.
- Tests cover read-only calls, missing capabilities, per-call Foundation denial, write audit requirements, exact approval/payload binding, denied approvals and output contract mismatches.

## Security boundaries

- Capability labels are not standalone permissions. The execution service obtains exact task-scoped grants from Foundation before a tool context is created, and the broker requires a fresh Foundation authorization for each tool invocation.
- A concrete adapter must enforce scope, provider policy, idempotency and safe input handling itself; the broker passes the context but cannot prove an adapter's internal implementation is correct.
- Approval verifier and audit sink must be backed by Foundation's durable Decision/Approval Registry and audit service before any real external side effect is enabled.
- No real email, messaging, search, browser or commercial dispatch adapter is connected by this increment.
- Any external dispatch remains blocked unless an exact Owner-approved record is verified for the exact recipient/content/action/scope; no automatic negotiation, offer acceptance or binding commitment is permitted.

**Acceptance boundary:** The broker contract and tests verify control flow only. They do not prove a live adapter, durable idempotency, actual delivery or production readiness.