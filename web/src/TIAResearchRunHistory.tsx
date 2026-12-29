import { useCallback, useEffect, useState } from "react";
import { tiaApi, TIAResearchRunCoverageItem } from "./api";

function ids(values: string[]) {
  return values.length ? values.join(", ") : "None";
}

export default function TIAResearchRunHistory({
  requestId, businessId, requestVersion,
}: {
  requestId: string; businessId: string; requestVersion: number;
}) {
  const [runs, setRuns] = useState<TIAResearchRunCoverageItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await tiaApi.researchRuns(requestId, businessId, 50);
      setRuns(result.items);
    } catch (reason) {
      setRuns([]);
      setError(reason instanceof Error ? reason.message : "Unable to load Research Desk run history.");
    } finally {
      setLoading(false);
    }
  }, [requestId, businessId]);

  useEffect(() => { void refresh(); }, [refresh]);

  return <section className="tia-run-history" aria-labelledby="tia-run-history-heading">
    <div className="section-heading">
      <div>
        <h2 id="tia-run-history-heading">Research Desk run history</h2>
        <p>Persisted query coverage for this exact Business and trade request.</p>
      </div>
      <button className="text-button" onClick={() => void refresh()} disabled={loading}>
        {loading ? "Refreshing…" : "Refresh runs"}
      </button>
    </div>
    <p className="coverage-boundary">
      Retry eligibility is derived from the server's persisted run record. Completed queries are never replayed.
      A separate exact-subset disclosure approval is required before a retry can execute.
    </p>
    {loading && <div className="loading">Loading persisted Research Desk runs…</div>}
    {error && <div className="error" role="alert"><b>Run history unavailable</b><span>{error}</span></div>}
    {!loading && !error && !runs.length && <div className="empty">
      No persisted Research Desk runs exist for this request yet. A run is recorded only after a governed search invocation returns and coverage persistence succeeds.
    </div>}
    {runs.map(run => {
      const stale = run.request_version !== requestVersion;
      return <article className="tia-run-card" key={run.run_id}>
        <div className="tia-run-card-head">
          <div><strong>{run.run_id}</strong><small>{new Date(run.created_at).toLocaleString()} · Request v{run.request_version}</small></div>
          <span className={stale ? "pill unknown" : "pill"}>{stale ? "STALE REQUEST VERSION" : run.run_status}</span>
        </div>
        <div className="tia-run-metrics">
          <span>Planned <b>{run.planned_query_ids.length}</b></span>
          <span>Attempted <b>{run.attempted_query_ids.length}</b></span>
          <span>Completed <b>{run.completed_query_ids.length}</b></span>
          <span>Incomplete <b>{run.incomplete_query_ids.length}</b></span>
          <span>Not started <b>{run.not_started_query_ids.length}</b></span>
          <span>Retry eligible <b>{stale ? 0 : run.eligible_retry_query_ids.length}</b></span>
        </div>
        <div className="tia-run-detail">
          <div><b>Provider attempts</b><span>{run.provider_attempts.length
            ? run.provider_attempts.map(item => `${item.provider_id} ${item.provider_version}`).join(" · ")
            : "No provider attempt recorded"}</span></div>
          <div><b>Completed query IDs</b><span>{ids(run.completed_query_ids)}</span></div>
          <div><b>Retry-eligible query IDs</b><span>{stale ? "Unavailable — request version changed" : ids(run.eligible_retry_query_ids)}</span></div>
          <div><b>Incomplete but not retry-eligible</b><span>{ids(run.incomplete_query_ids.filter(id => !run.eligible_retry_query_ids.includes(id)))}</span></div>
          {run.prior_run_id && <div><b>Prior run</b><span>{run.prior_run_id}</span></div>}
        </div>
        <details>
          <summary>Coverage digests and query sets</summary>
          <small>Plan digest: {run.plan_digest}</small>
          <small>Payload digest: {run.payload_digest}</small>
          <small>Attempted: {ids(run.attempted_query_ids)}</small>
          <small>Not started: {ids(run.not_started_query_ids)}</small>
          <small>Retryable failures: {ids(run.retryable_query_ids)}</small>
        </details>
      </article>;
    })}
  </section>;
}
