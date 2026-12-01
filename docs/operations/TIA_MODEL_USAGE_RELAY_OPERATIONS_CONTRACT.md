# TIA Model-Usage Audit Relay — Caller-Owned Operations Contract

Status: reference/development operations contract. This document does not authorize production operation.

## Purpose and boundary

The routed LOCAL/FREE model runtime exposes `model_usage_audit_relay`. Runtime composition does not start a scheduler, background thread, worker, or network activity. The application/operator that owns the runtime must explicitly schedule bounded calls to the relay.

The relay delivers payload-free `tia.model_usage.*` audit events from the transactional model-usage outbox to Foundation. It is separate from provider-tool billing/settlement. It does not meter tokens, calculate cost, attest provider receipts, or authorize PAID targets.

SQLite usage and Foundation repositories are reference/development adapters only. This contract is not evidence of production durability, high availability, external immutable audit anchoring, or a production SLO.

## Supported bounded API

Use `SQLiteModelUsageAuditOutboxRelay.relay_batch(limit=N)` for scheduled operation.

The call returns `ModelUsageRelayBatchResult` with:
- `attempted_count`: number of pending records selected for this batch;
- `delivered_count`: number newly acknowledged as delivered;
- `failed_outbox_ids`: identifiers of records whose attempt raised an exception; no exception text or payload is exposed;
- `pending_count`: pending records after the batch;
- `oldest_pending_at`: UTC-aware event timestamp of the oldest pending record, or `None`.

The batch is bounded. Each failed record remains pending; later scheduled ticks may retry it. The relay uses deterministic Foundation event IDs and append-or-confirm semantics, so an append that succeeded before a transport/acknowledgement failure can be confirmed on a later attempt without creating a duplicate immutable event.

The existing `snapshot()` method provides pending count, delivered count, and oldest pending timestamp. These are health observations, not proof that an independent audit anchor or production store is healthy.

## Caller-owned scheduler requirements

The scheduler belongs to the embedding application or operations platform, not to TIA runtime composition.

1. Configure an explicit, bounded batch size (1–1000; start conservatively).
2. Invoke `relay_batch(limit=...)` on a configured cadence selected by the owning operator. There is no universal cadence or latency objective established by this reference implementation.
3. Prevent overlapping relay ticks against the same usage database. Use one scheduler owner/leader for the reference deployment; do not assume this SQLite implementation is a distributed lease service.
4. Bound each tick by the batch limit. Do not add an unbounded drain loop or tight retry loop. A failed record is eligible on a later scheduled tick.
5. Keep the scheduler lifecycle explicit: start, stop, and shutdown are controlled by the host application. Do not start it as an import side effect or as a side effect of `build_tia_agent_runtime`.
6. Treat a process restart as normal: reopen the same durable usage and Foundation stores, reconstruct the relay with a trusted actor resolver, then resume on the next scheduled tick. Never delete or manually mark pending records delivered to clear a backlog.
7. Use UTC for timestamps and age calculations. Handle a missing oldest timestamp as an empty queue, not as a zero-age event.

Illustrative host-owned loop (pseudocode; not a packaged scheduler):

```python
result = runtime.model_usage_audit_relay.relay_batch(limit=configured_batch_size)
metrics.set_gauge("tia_model_usage_outbox_pending", result.pending_count)
metrics.set_gauge(
    "tia_model_usage_outbox_oldest_pending_age_seconds",
    age_seconds_utc(result.oldest_pending_at) if result.oldest_pending_at else 0,
)
metrics.increment("tia_model_usage_outbox_attempted", result.attempted_count)
metrics.increment("tia_model_usage_outbox_delivered", result.delivered_count)
metrics.set_gauge("tia_model_usage_outbox_failed_last_batch", len(result.failed_outbox_ids))
```

The host must catch and report an exception escaping the batch call (for example, a database/snapshot failure). Do not log exception messages if they may disclose infrastructure details or credentials. Failed IDs are diagnostic identifiers, not retry instructions; retry is performed by the next bounded tick.

## Monitoring and alert policy

Export, at minimum:
- pending record count;
- oldest pending age in seconds;
- delivered count (counter or cumulative gauge);
- attempted and delivered counts per tick;
- failed record count per tick;
- last successful tick time and last batch-level exception time, maintained by the host scheduler.

The operator must set backlog and age thresholds according to the consuming Business's risk and operational objectives. The repository defines no approved numeric alert threshold, polling interval, SLO, RTO, or RPO. Alert when pending age or backlog exceeds the operator-approved threshold, when the backlog grows across successive ticks, or when the scheduler stops reporting successful ticks. A zero pending count alone does not prove Foundation audit integrity.

Do not include prompts, model outputs, tokens, costs, credentials, raw exception text, or commercial payloads in metrics or logs. Keep identifiers access-controlled and retention-limited.

## Failure and recovery behavior

| Condition | Required caller behavior |
|---|---|
| Foundation unavailable / append not confirmed | Leave event pending; record batch failure; retry only on a later bounded tick |
| Append may have succeeded but acknowledgement failed | Preserve pending event; next attempt confirms the deterministic Foundation event before acknowledgement |
| Actor resolution fails | Keep event pending; alert through host-owned monitoring; do not substitute a guessed actor |
| Usage DB unavailable or batch call raises | Record scheduler failure; do not clear or recreate the outbox |
| Process restart | Reopen the same stores and resume; rely on deterministic event identity and append-or-confirm |
| Backlog exceeds configured threshold | Alert and investigate Foundation/store/scheduler health; do not bypass audit or discard events |

Never release model invocation quota because audit delivery is delayed. Never replay a model invocation to repair an audit-delivery failure. Never treat a diagnostic usage receipt as financial evidence.

## Production gates remain separate

Before any production relay is considered, the blockers in Issues #455 and #521 must provide approved production persistence, workload identity issuer/key custody and rotation/revocation, independent immutable audit anchoring, backup/restore, monitoring, alert ownership, and operational acceptance. A production scheduler, distributed coordination, availability guarantees, and numeric SLOs require a separately reviewed design and evidence.

PAID model targets, paid services, subscriptions, credits, live provider credentials, paid fallback, production deployment, and outbound commercial actions remain unauthorized.
