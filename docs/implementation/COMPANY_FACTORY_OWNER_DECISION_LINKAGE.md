# Company Factory Post-Preflight Owner Decision Linkage

## Purpose

This increment adds a separate, persisted Owner decision after a Company Factory preflight reaches `READY_FOR_OWNER_DECISION`. It is a Group Foundation / Company Factory capability, not a TIA feature.

## Existing authority boundary

The earlier `company.registry.create` approval remains responsible only for the planned Company/Business registry creation boundary. The new action is `company.factory.post_preflight_decide`; the two decisions are not interchangeable.

The implementation reuses the Foundation Approval Workflow as the sole state machine:

`Draft → Submitted → independently Reviewed → final Owner decision`

The new decision artifact is immutable and uniquely bound to one preflight and one Foundation approval request. The Foundation approval request remains the canonical lifecycle state and approval record.

## Exact source binding and freshness

Before request creation, submission, independent review and final Owner decision, the service reloads the persisted source chain using the shared SQLite connection:

- latest Company Blueprint ID/version for the exact brief and scope;
- exact planned Provisioning record;
- exact Operating Plan;
- exact Role Package Set;
- exact Workflow Spec Set;
- exact non-production Environment Plan;
- exact latest persisted four-dimensional Readiness Assessment Set;
- exact persisted `READY_FOR_OWNER_DECISION` preflight.

The service rebuilds the preflight from those current persisted records and requires byte-model equality with the stored preflight result. A missing, blocked, stale, superseded or mismatched source chain fails closed.

## Scope, authority and separation of duties

- Exact Group/Company/Business scope is retained in the immutable decision artifact and rechecked against the Foundation registry.
- The new action must have an active `OWNER_ONLY` authority rule with independent review required.
- Requester and preparer must be registered workforce employees.
- The existing Foundation workflow accepts direct authenticated Owner decisions from Submitted; optional functional assessment is not a prerequisite.
- Only the reserved Owner principal can make the final decision.
- Rejection requires a reason; Foundation workflow audit captures each transition and outcome.

## Permitted outcome and prohibited side effects

An approval authorizes only this named next stage:

`company_factory.workforce_operating_model_provisioning_preparation`

The decision service itself does not grant permissions, create or activate identities, assign or activate workforce, deploy systems, connect integrations, publish interfaces, create Legal Entities, execute contracts or payments, hire, launch, or authorize production/commercial operation.

## Persistence and limitations

The decision artifact repository is an append-only SQLite reference adapter. It must share the Foundation SQLite connection so decision creation and Foundation approval transitions participate in the same transaction. This is not a production database approval, tamper-proof audit guarantee, Company Factory operational acceptance, or TIA resume authorization.

No live credentials, paid services, production deployment, activation or external commitment is performed by this increment.
