import { useCallback, useEffect, useState } from "react";
import {
  tiaApi, TIAResearchAttemptAlreadyClaimedError, TIAResearchDeskDisclosureResponse,
  TIAResearchDeskPlanResponse, TIAResearchDeskRunResponse, TIAResearchRunCoverageItem,
  TIAResearchAttemptEvent, TIAD03ProjectEvidenceResponse,
} from "./api";

function ids(values: string[]) {
  return values.length ? values.join(", ") : "None";
}

function newIdempotencyKey(prefix: string) {
  const value = typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `${prefix}-${value}`;
}

function approvalStatus(value: string | undefined) {
  return (value ?? "unknown").toLowerCase();
}

type ResearchLead = {
  lead_id: string; query_id: string; title: string; url: string;
};

function safeResearchUrl(value: string) {
  try {
    const parsed = new URL(value);
    return (parsed.protocol === "https:" || parsed.protocol === "http:")
      && !parsed.username && !parsed.password
      ? parsed.toString() : null;
  } catch { return null; }
}

export function ResearchLeadResults({
  heading, providerId, leads,
}: { heading: string; providerId: string; leads: ResearchLead[] }) {
  return <article className="tia-run-card" aria-label={heading}>
    <div className="tia-run-card-head">
      <div><strong>{heading}</strong><small>{providerId} · {leads.length} discovered lead(s)</small></div>
      <span className="pill">LEAD ONLY</span>
    </div>
    <p className="coverage-boundary">
      Search results are discovery leads, not verified identities, proven product capabilities,
      current stock, supplier-confirmed availability or binding offers. Review each source before
      creating or qualifying a counterparty. These result details are shown for this session only;
      persisted run history retains coverage metadata, not provider result content.
    </p>
    {!leads.length && <p className="coverage-boundary">No leads were returned in this execution.</p>}
    {leads.map((lead, index) => {
      const url = safeResearchUrl(lead.url);
      return <div className="tia-run-query" key={lead.lead_id || `${lead.query_id}-${index}`}>
        <b>{lead.title?.trim() || url || `Research lead ${index + 1}`}</b>
        <span>Query: {lead.query_id}</span>
        {url
          ? <a href={url} target="_blank" rel="noopener noreferrer">{url}</a>
          : <span>Source link omitted: result did not contain a valid HTTP(S) URL.</span>}
      </div>;
    })}
  </article>;
}

export function D03EvidenceMetadata({
  result, loading, onLoadMore, projectId, linking, onProjectIdChange, onLink,
}: {
  result: TIAD03ProjectEvidenceResponse;
  loading: boolean;
  onLoadMore: () => void;
  projectId: string;
  linking: boolean;
  onProjectIdChange: (value: string) => void;
  onLink: () => void;
}) {
  return <article className="tia-run-card" aria-label="D03 source evidence metadata">
    <div className="tia-run-card-head">
      <div><strong>D03 source evidence</strong><small>
        {result.project_id
          ? `${result.project_id} · Project v${result.project_version} · Request v${result.request_version}`
          : `Request v${result.request_version}`}
      </small></div>
      <span className="pill">{result.link_status.replace(/_/g, " ")}</span>
    </div>
    <p className="coverage-boundary">
      D03 remains the source/evidence system of record. This is read-only metadata: no target page
      is fetched here and no document bytes, storage references or content hashes are exposed.
      D03 evidence status does not by itself approve a TIA commercial claim, verify stock or confirm an offer.
    </p>
    {result.link_status === "NOT_LINKED" && <p className="coverage-boundary">
      No immutable D03 project link exists for this exact TIA request version. No project is guessed.
    </p>}
    {result.link_status === "STALE_LINK" && <p className="coverage-boundary">
      A D03 project link exists only for an earlier request version. Link this request version to an active D03 project version that is not already bound elsewhere.
    </p>}
    {result.link_status === "LINKED" && <p className="coverage-boundary">
      Immutable link {result.link_id} binds this exact TIA request version to D03 project version {result.project_version}.
    </p>}
    {(result.link_status === "NOT_LINKED" || result.link_status === "STALE_LINK") && <div className="tia-d03-link-form">
      <label>
        Exact active D03 Project ID for TIA request v{result.request_version}
        <input value={projectId} onChange={event => onProjectIdChange(event.target.value)}
          maxLength={128} placeholder="Paste the exact D03 project ID" />
      </label>
      <p className="coverage-boundary">
        Owner-only action. Creates an immutable reference for this request version; it does not create
        or modify the D03 project or its evidence. A different project cannot replace this link.
      </p>
      <button className="refresh" onClick={onLink} disabled={linking || !projectId.trim()}>
        {linking ? "Linking…" : "Link exact active D03 project"}
      </button>
    </div>}
    {result.link_status === "LINKED" && result.page_outcome === "denied" && <p className="coverage-boundary">
      D03 denied this evidence read under its own research.read authorization. No evidence records were returned.
    </p>}
    {result.link_status === "LINKED" && result.page_outcome && !["complete", "incomplete"].includes(result.page_outcome) && result.page_outcome !== "denied" && <p className="coverage-boundary">
      D03 read outcome: {result.page_outcome.toUpperCase()}. Treat the evidence set as unavailable or unknown.
    </p>}
    {result.items.map(item => {
      const url = safeResearchUrl(item.source_url ?? "");
      return <div className="tia-run-query" key={`${item.evidence_id}-${item.version}`}>
        <b>{item.title}</b>
        <span>{item.publisher} · {item.status.toUpperCase()}</span>
        <span>Source {item.source_id} · Evidence {item.evidence_id} · v{item.version}</span>
        <span>Published {item.published_at} · Retrieved {item.retrieved_at}</span>
        {item.verified_by && <span>D03 verified by {item.verified_by}{item.verified_at ? ` · ${item.verified_at}` : ""}</span>}
        {url
          ? <a href={url} target="_blank" rel="noopener noreferrer">{url}</a>
          : <span>Source link omitted: invalid or credential-bearing URL.</span>}
      </div>;
    })}
    {result.link_status === "LINKED" && result.page_outcome !== "denied" && !result.items.length && <p className="coverage-boundary">
      No evidence records were returned on this page.
    </p>}
    {result.link_status === "LINKED" && result.page_outcome === "incomplete" && <p className="coverage-boundary">
      D03 marked this read incomplete. The visible items are not an exhaustive evidence set.
    </p>}
    {result.read_complete && <p className="coverage-boundary">D03 confirmed the terminal page for this evidence snapshot.</p>}
    {result.next_cursor && <div className="tia-research-controls">
      <button className="text-button" onClick={onLoadMore} disabled={loading}>
        {loading ? "Loading…" : "Load more D03 evidence"}
      </button>
    </div>}
  </article>;
}

type RetryPreparation = {
  priorRunId: string;
  queryIds: string[];
  disclosureKey: string;
  executionKey: string;
  disclosure: TIAResearchDeskDisclosureResponse & { prior_run_id: string };
};

export default function TIAResearchRunHistory({
  requestId, businessId, requestVersion,
}: {
  requestId: string; businessId: string; requestVersion: number;
}) {
  const [runs, setRuns] = useState<TIAResearchRunCoverageItem[]>([]);
  const [attemptEvents, setAttemptEvents] = useState<TIAResearchAttemptEvent[]>([]);
  const [attemptEventsTruncated, setAttemptEventsTruncated] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [actionNotice, setActionNotice] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [plan, setPlan] = useState<TIAResearchDeskPlanResponse | null>(null);
  const [disclosure, setDisclosure] = useState<TIAResearchDeskDisclosureResponse | null>(null);
  const [disclosureKey, setDisclosureKey] = useState("");
  const [executionKey, setExecutionKey] = useState("");
  const [runResult, setRunResult] = useState<TIAResearchDeskRunResponse | null>(null);
  const [retry, setRetry] = useState<RetryPreparation | null>(null);
  const [retryResult, setRetryResult] = useState<TIAResearchDeskRunResponse | null>(null);
  const [decisionReason, setDecisionReason] = useState("");
  const [d03Evidence, setD03Evidence] = useState<TIAD03ProjectEvidenceResponse | null>(null);
  const [d03EvidenceLoading, setD03EvidenceLoading] = useState(false);
  const [d03EvidenceError, setD03EvidenceError] = useState("");
  const [d03ProjectId, setD03ProjectId] = useState("");
  const [d03ProjectLinking, setD03ProjectLinking] = useState(false);
  const [d03ProjectLinkNotice, setD03ProjectLinkNotice] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [result, attempts] = await Promise.all([
        tiaApi.researchRuns(requestId, businessId, 50),
        tiaApi.researchAttempts(requestId, businessId, 200),
      ]);
      setRuns(result.items);
      setAttemptEvents(attempts.items);
      setAttemptEventsTruncated(attempts.truncated);
    } catch (reason) {
      setRuns([]);
      setAttemptEvents([]);
      setAttemptEventsTruncated(false);
      setError(reason instanceof Error ? reason.message : "Unable to load Research Desk run history.");
    } finally {
      setLoading(false);
    }
  }, [requestId, businessId]);

  useEffect(() => {
    setPlan(null); setDisclosure(null); setDisclosureKey(""); setExecutionKey("");
    setRunResult(null); setRetry(null); setRetryResult(null);
    setActionError(""); setActionNotice("");
    setD03Evidence(null); setD03EvidenceError("");
    setD03ProjectId(""); setD03ProjectLinkNotice("");
    void refresh();
  }, [refresh, requestVersion]);

  async function loadD03Evidence(cursor?: string) {
    setD03EvidenceLoading(true);
    setD03EvidenceError("");
    if (!cursor) setD03Evidence(null);
    try {
      const result = await tiaApi.d03ProjectEvidence(requestId, businessId, 50, cursor);
      setD03Evidence(current => cursor && current
        && current.request_version === result.request_version
        && current.project_id === result.project_id
        ? { ...result, items: [...current.items, ...result.items] }
        : result);
    } catch (reason) {
      setD03EvidenceError(reason instanceof Error ? reason.message : "Unable to read D03 evidence metadata.");
    } finally { setD03EvidenceLoading(false); }
  }

  async function linkD03Project() {
    if (!d03Evidence || !["NOT_LINKED", "STALE_LINK"].includes(d03Evidence.link_status)) {
      setD03EvidenceError("Load D03 evidence first and confirm the current request version before linking.");
      return;
    }
    if (!d03ProjectId.trim()) return;
    setD03ProjectLinking(true);
    setD03EvidenceError("");
    setD03ProjectLinkNotice("");
    try {
      const result = await tiaApi.linkD03Project(requestId, businessId, d03ProjectId.trim());
      setD03ProjectLinkNotice(result.created
        ? `Linked TIA request v${result.request_version} to active D03 project v${result.project_version}.`
        : `This exact TIA request version was already linked to D03 project v${result.project_version}.`);
      setD03ProjectId("");
      await loadD03Evidence();
    } catch (reason) {
      setD03EvidenceError(reason instanceof Error ? reason.message : "Unable to link the D03 project.");
    } finally { setD03ProjectLinking(false); }
  }

  async function previewPlan() {
    setActionLoading(true); setActionError(""); setActionNotice("");
    setDisclosure(null); setDisclosureKey(""); setExecutionKey(""); setRunResult(null);
    try {
      setPlan(await tiaApi.planResearchDesk(requestId, businessId));
      setActionNotice("Research plan prepared. No provider search has been executed.");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Unable to prepare the Research Desk plan.");
    } finally { setActionLoading(false); }
  }

  async function prepareDisclosure(existingKey = disclosureKey) {
    const planDigest = plan?.query_handoff?.query_plan.content_digest
      ?? plan?.exploratory_plan?.content_digest ?? "unplanned";
    const storageKey = `tia:research-disclosure:${businessId}:${requestId}:${planDigest}`;
    let storedKey: string | null = null;
    try { if (typeof sessionStorage !== "undefined") storedKey = sessionStorage.getItem(storageKey); } catch { /* optional browser persistence */ }
    const key = existingKey || storedKey || newIdempotencyKey("tia-disclosure");
    try { if (typeof sessionStorage !== "undefined") sessionStorage.setItem(storageKey, key); } catch { /* server remains authoritative */ }
    setDisclosureKey(key);
    setActionLoading(true); setActionError(""); setActionNotice("");
    try {
      const result = await tiaApi.prepareResearchDisclosure(requestId, businessId, key);
      setDisclosure(result);
      setExecutionKey(current => current || newIdempotencyKey("tia-research-run"));
      setActionNotice("Exact provider-bound disclosure is prepared. Search will remain blocked until approval is confirmed.");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Unable to prepare search disclosure.");
    } finally { setActionLoading(false); }
  }

  async function decideDisclosure(approvalRequestId: string, approved: boolean) {
    if (!approved && !decisionReason.trim()) {
      setActionError("A reason is required to reject a disclosure.");
      return;
    }
    setActionLoading(true); setActionError(""); setActionNotice("");
    try {
      const result = await tiaApi.decideResearchDisclosure(
        approvalRequestId, businessId, approved, decisionReason.trim(),
      );
      setDisclosure(current => current ? {
        ...current,
        approval_status: current.approval_request_id === approvalRequestId
          ? result.status : current.approval_status,
        additional_provider_preparations: current.additional_provider_preparations?.map(item =>
          item.approval_request_id === approvalRequestId
            ? { ...item, approval_status: result.status } : item),
      } : current);
      setRetry(current => current ? {
        ...current,
        disclosure: {
          ...current.disclosure,
          approval_status: current.disclosure.approval_request_id === approvalRequestId
            ? result.status : current.disclosure.approval_status,
          additional_provider_preparations: current.disclosure.additional_provider_preparations?.map(item =>
            item.approval_request_id === approvalRequestId
              ? { ...item, approval_status: result.status } : item),
        },
      } : current);
      setDecisionReason("");
      setActionNotice(approved
        ? "Foundation recorded the Owner approval for this exact provider disclosure."
        : "Foundation recorded the Owner rejection. This disclosure cannot authorize search.");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Foundation could not record the Owner decision.");
    } finally { setActionLoading(false); }
  }

  async function executeInitialRun() {
    if (!disclosure || approvalStatus(disclosure.approval_status) !== "approved") return;
    const key = executionKey || newIdempotencyKey("tia-research-run");
    setExecutionKey(key);
    setActionLoading(true); setActionError(""); setActionNotice("");
    try {
      const result = await tiaApi.runResearchDesk(requestId, businessId, key);
      setRunResult(result);
      setActionNotice(result.run_id
        ? `Research run ${result.run_id} completed; coverage persistence: ${result.coverage_persistence_status}.`
        : `Research execution returned; coverage persistence: ${result.coverage_persistence_status}. No retryable run ID was issued.`);
      await refresh();
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Research Desk execution was not completed.");
    } finally { setActionLoading(false); }
  }

  async function prepareRetry(run: TIAResearchRunCoverageItem, refreshApproval = false) {
    const stale = run.request_version !== requestVersion;
    if (stale || !run.eligible_retry_query_ids.length) return;
    const reuse = refreshApproval && retry?.priorRunId === run.run_id;
    const key = reuse ? retry.disclosureKey : newIdempotencyKey("tia-retry-disclosure");
    const execution = reuse ? retry.executionKey : newIdempotencyKey("tia-retry-run");
    if (!reuse) setRetryResult(null);
    setActionLoading(true); setActionError(""); setActionNotice("");
    try {
      const result = await tiaApi.prepareResearchRetry(
        requestId, businessId, run.run_id, run.eligible_retry_query_ids, key,
      );
      setRetry({
        priorRunId: run.run_id, queryIds: run.eligible_retry_query_ids,
        disclosureKey: key, executionKey: execution, disclosure: result,
      });
      setActionNotice("Exact retry subset prepared from server-recorded eligible query IDs. A separate approval is required.");
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "Unable to prepare the exact retry subset.");
    } finally { setActionLoading(false); }
  }

  async function executeRetry() {
    if (!retry || approvalStatus(retry.disclosure.approval_status) !== "approved") return;
    setActionLoading(true); setActionError(""); setActionNotice("");
    try {
      const result = await tiaApi.runResearchRetry(
        requestId, businessId, retry.priorRunId, retry.queryIds, retry.executionKey,
      );
      setRetryResult(result);
      setActionNotice(result.run_id
        ? `Retry run ${result.run_id} persisted and linked to ${retry.priorRunId}.`
        : "Retry returned results, but coverage persistence was unavailable; no further retry can be derived from this run.");
      await refresh();
    } catch (reason) {
      if (reason instanceof TIAResearchAttemptAlreadyClaimedError) {
        setRetryResult(null);
        setActionNotice(
          `Retry attempt ${reason.runId} was already claimed. Run history is being refreshed; this does not indicate that the attempt has completed.`,
        );
        await refresh();
      } else {
        setActionError(reason instanceof Error ? reason.message : "The exact subset retry was not completed.");
      }
    } finally { setActionLoading(false); }
  }

  const plannedQueries = plan?.query_handoff?.query_plan.queries
    ?? plan?.exploratory_plan?.queries ?? [];
  const currentPlanDigest = plan?.query_handoff?.query_plan.content_digest
    ?? plan?.exploratory_plan?.content_digest;
  const hasCurrentRun = !!currentPlanDigest && runs.some(run =>
    run.request_version === requestVersion && run.plan_digest === currentPlanDigest,
  );
  const initialApproved = approvalStatus(disclosure?.approval_status) === "approved";
  const retryApproved = approvalStatus(retry?.disclosure.approval_status) === "approved";

  return <section className="tia-run-history" aria-labelledby="tia-run-history-heading">
    <div className="section-heading">
      <div>
        <h2 id="tia-run-history-heading">Research Desk</h2>
        <p>Plan, disclose, execute and inspect governed research for this exact Business request.</p>
      </div>
      <button className="text-button" onClick={() => void refresh()} disabled={loading || actionLoading}>
        {loading ? "Refreshing…" : "Refresh runs"}
      </button>
    </div>
    <p className="coverage-boundary">
      Planning performs no provider search. Disclosure creates an approval request; external search runs only after approval.
      Completed queries are never replayed. Supplier contact is not initiated here.
    </p>

    <div className="tia-research-controls">
      <button className="refresh" onClick={() => void previewPlan()} disabled={actionLoading}>
        {actionLoading && !plan ? "Planning…" : "Preview research plan"}
      </button>
      {plan && <button className="refresh" onClick={() => void prepareDisclosure()} disabled={actionLoading || hasCurrentRun}>
        Prepare provider disclosure
      </button>}
      {disclosure && <>
        <button className="text-button" onClick={() => void prepareDisclosure(disclosureKey)} disabled={actionLoading}>
          Refresh approval status
        </button>
        <button className="refresh" onClick={() => void executeInitialRun()}
          disabled={actionLoading || !initialApproved || !!runResult || hasCurrentRun}>
          Execute approved research
        </button>
      </>}
    </div>

    <label className="tia-decision-reason">
      Rejection reason (required only when rejecting)
      <textarea value={decisionReason} onChange={event => setDecisionReason(event.target.value)} maxLength={2000}
        placeholder="Explain why this exact disclosure should not be approved." />
    </label>
    {actionLoading && <div className="loading">Processing the requested Research Desk action…</div>}
    {actionError && <div className="error" role="alert"><b>Research Desk action unavailable</b><span>{actionError}</span></div>}
    {actionNotice && <div className="tia-success" role="status">{actionNotice}</div>}

    {hasCurrentRun && <p className="coverage-boundary">A persisted run already exists for this exact request version and plan. Use the exact-subset retry controls below for eligible queries instead of replaying the full plan.</p>}

    {plan && <article className="tia-run-card">
      <div className="tia-run-card-head">
        <div><strong>Plan preview · {plan.disposition}</strong><small>{plan.request_id} · Request v{plan.request_version}</small></div>
        <span className="pill">{plan.query_count} query cell(s)</span>
      </div>
      <div className="tia-run-metrics">
        <span>Source targets <b>{plan.source_target_count}</b></span>
        <span>Coverage denominator <b>{plan.coverage_denominator}</b></span>
        <span>Selected countries <b>{plan.adaptive_country_map?.selected_count ?? 0}</b></span>
        <span>Exploratory countries <b>{plan.adaptive_country_map?.exploratory_count ?? 0}</b></span>
        <span>Deferred countries <b>{plan.adaptive_country_map?.deferred_count ?? 0}</b></span>
        <span>Uncovered cells <b>{plan.uncovered_cells.length}</b></span>
      </div>
      {plan.disposition_reason && <p className="coverage-boundary">{plan.disposition_reason}</p>}
      <details>
        <summary>Review planned search queries ({plannedQueries.length})</summary>
        {plannedQueries.map(query => <div className="tia-run-query" key={query.query_id}>
          <b>{query.query_id} · {query.language} · {query.source_category}</b>
          <span>{query.query_text}</span>
        </div>)}
      </details>
    </article>}

    {disclosure && <article className="tia-run-card">
      <div className="tia-run-card-head">
        <div><strong>Provider disclosure</strong><small>{disclosure.provider_id} · {disclosure.provider_version} · {disclosure.service_id}</small></div>
        <span className={initialApproved ? "pill accepted" : "pill unknown"}>{disclosure.approval_status.toUpperCase()}</span>
      </div>
      <div className="tia-run-detail">
        <div><b>Approval request</b><span>{disclosure.approval_request_id}</span></div>
        <div><b>Evidence reference</b><span>{disclosure.evidence_ref}</span></div>
        <div><b>Expires</b><span>{new Date(disclosure.expires_at).toLocaleString()}</span></div>
        <div><b>Exact queries disclosed</b><span>{disclosure.queries.length}</span></div>
      </div>
      {disclosure.additional_provider_preparations?.map(item => <p className="coverage-boundary" key={item.approval_request_id}>
        Fallback {item.provider_id} {item.provider_version}: {item.approval_status.toUpperCase()} · {item.approval_request_id}
      </p>)}
      <details>
        <summary>Exact outbound query payload</summary>
        {disclosure.queries.map(query => <div className="tia-run-query" key={query.query_id}>
          <b>{query.query_id} · {query.language} · {query.country_code ?? query.country_text ?? "Unresolved country"}</b>
          <span>{query.query_text}</span>
        </div>)}
      </details>
      {!initialApproved && <p className="coverage-boundary">
        Approval is not yet confirmed. The exact query payload above is bound to this Foundation request and provider.
      </p>}
      {["submitted", "reviewed"].includes(approvalStatus(disclosure.approval_status)) && <>
        <div className="tia-research-controls">
          <button className="refresh" onClick={() => void decideDisclosure(disclosure.approval_request_id, true)} disabled={actionLoading}>
            Approve exact {disclosure.provider_id} disclosure
          </button>
          <button className="text-button" onClick={() => void decideDisclosure(disclosure.approval_request_id, false)} disabled={actionLoading || !decisionReason.trim()}>
            Reject disclosure
          </button>
        </div>
      </>}
      {disclosure.additional_provider_preparations?.map(item =>
        ["submitted", "reviewed"].includes(approvalStatus(item.approval_status)) && <div className="tia-research-controls" key={item.approval_request_id}>
          <span className="coverage-boundary">Fallback {item.provider_id} {item.provider_version} uses the same exact query payload shown above.</span>
          <button className="refresh" onClick={() => void decideDisclosure(item.approval_request_id, true)} disabled={actionLoading}>
            Approve fallback disclosure
          </button>
          <button className="text-button" onClick={() => void decideDisclosure(item.approval_request_id, false)} disabled={actionLoading || !decisionReason.trim()}>
            Reject fallback
          </button>
        </div>)}
    </article>}

    {runResult && <article className="tia-run-card">
      <div className="tia-run-card-head">
        <div><strong>Latest execution</strong><small>{runResult.run_id ?? "No persisted run ID"}</small></div>
        <span className="pill">{runResult.coverage_persistence_status}</span>
      </div>
      <div className="tia-run-metrics">
        <span>Leads <b>{runResult.execution?.search_result.leads.length ?? 0}</b></span>
        <span>Completed queries <b>{runResult.execution?.search_result.completed_query_ids.length ?? 0}</b></span>
        <span>Incomplete <b>{runResult.execution?.search_result.incomplete_query_ids.length ?? 0}</b></span>
        <span>Not started <b>{runResult.execution?.search_result.not_started_query_ids.length ?? 0}</b></span>
        <span>Fallback used <b>{runResult.fallback_used ? "Yes" : "No"}</b></span>
      </div>
    </article>}

    {retryResult && <article className="tia-run-card">
      <div className="tia-run-card-head">
        <div><strong>Latest exact-subset retry</strong><small>{retryResult.run_id ?? "No persisted run ID"}</small></div>
        <span className="pill">{retryResult.coverage_persistence_status}</span>
      </div>
    </article>}
    {runResult?.execution && <ResearchLeadResults
      heading="Initial research leads"
      providerId={runResult.execution.search_result.provider_id}
      leads={runResult.execution.search_result.leads}
    />}
    {retryResult?.execution && <ResearchLeadResults
      heading="Exact-subset retry leads"
      providerId={retryResult.execution.search_result.provider_id}
      leads={retryResult.execution.search_result.leads}
    />}
    <article className="tia-run-card">
      <div className="tia-run-card-head">
        <div><strong>D03 source evidence</strong><small>Exact current TIA request/project link · D03-authorized read only</small></div>
        <button className="refresh" onClick={() => void loadD03Evidence()} disabled={d03EvidenceLoading}>
          {d03EvidenceLoading ? "Loading…" : "Load D03 evidence"}
        </button>
      </div>
      {d03EvidenceError && <div className="error" role="alert">{d03EvidenceError}</div>}
      {d03ProjectLinkNotice && <div className="notice" role="status">{d03ProjectLinkNotice}</div>}
      {d03Evidence && <D03EvidenceMetadata
        result={d03Evidence}
        loading={d03EvidenceLoading}
        onLoadMore={() => void loadD03Evidence(d03Evidence.next_cursor ?? undefined)}
        projectId={d03ProjectId}
        linking={d03ProjectLinking}
        onProjectIdChange={setD03ProjectId}
        onLink={() => void linkD03Project()}
      />}
    </article>

    <div className="section-heading">
      <div><h2>Provider attempt lifecycle</h2><p>Durable invocation intent · {attemptEvents.length} event(s).</p></div>
    </div>
    {attemptEventsTruncated && <div className="coverage-boundary">Showing the latest 200 attempt events. Older events may exist; absence from this view does not prove that an older attempt is resolved.</div>}
    {!attemptEvents.length && <div className="empty">No durable provider-attempt events are recorded for this request.</div>}
    {(() => {
      const latest = new Map<string, TIAResearchAttemptEvent>();
      for (const event of attemptEvents) latest.set(`${event.run_id}:${event.provider_id}:${event.service_id}`, event);
      return [...latest.values()].map(event => {
        const unresolved = event.event_type === "STARTED";
        const unknown = event.event_type === "UNKNOWN";
        return <article className="tia-run-card" key={event.event_id}>
          <div className="tia-run-card-head">
            <div><strong>{event.run_id}</strong><small>{event.provider_id} {event.provider_version} · {new Date(event.occurred_at).toLocaleString()}</small></div>
            <span className={unresolved || unknown ? "pill unknown" : "pill"}>{unresolved ? "UNRESOLVED — DO NOT AUTO-RETRY" : event.event_type}</span>
          </div>
          <div className="tia-run-detail">
            <div><b>Service</b><span>{event.service_id}</span></div>
            {event.prior_run_id && <div><b>Parent run</b><span>{event.prior_run_id}</span></div>}
            <div><b>Planned query IDs</b><span>{ids(event.planned_query_ids)}</span></div>
            <div><b>Reason</b><span>{event.reason_code ?? "Not supplied"}</span></div>
          </div>
          {unresolved && <p className="coverage-boundary">A durable STARTED event has no later terminal event in the visible history. The provider outcome may be ambiguous; this attempt is not retry-eligible.</p>}
          {unknown && <p className="coverage-boundary">The provider invocation outcome is unknown. Do not replay these query IDs automatically.</p>}
        </article>;
      });
    })()}

    <div className="section-heading">
      <div><h2>Persisted run history</h2><p>Exact Business scope · {runs.length} recent run(s).</p></div>
    </div>
    {loading && <div className="loading">Loading persisted Research Desk runs…</div>}
    {error && <div className="error" role="alert"><b>Run history unavailable</b><span>{error}</span></div>}
    {!loading && !error && !runs.length && <div className="empty">
      No persisted Research Desk runs exist for this request yet. A run is recorded only after a governed search invocation returns and coverage persistence succeeds.
    </div>}
    {runs.map(run => {
      const stale = run.request_version !== requestVersion;
      const isPrepared = retry?.priorRunId === run.run_id;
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
        {!stale && run.eligible_retry_query_ids.length > 0 && <div className="tia-research-controls">
          <button className="text-button" onClick={() => void prepareRetry(run, isPrepared)} disabled={actionLoading}>
            {isPrepared ? "Refresh retry approval" : "Prepare exact-subset retry"}
          </button>
          {isPrepared && <button className="refresh" onClick={() => void executeRetry()}
            disabled={actionLoading || !retryApproved || retryResult?.prior_run_id === retry?.priorRunId}>
            Execute approved retry
          </button>}
        </div>}
        {isPrepared && retry && <>
        <div className="tia-run-detail">
          <div><b>Retry approval</b><span>{retry.disclosure.approval_status.toUpperCase()} · {retry.disclosure.approval_request_id}</span></div>
          <div><b>Exact query IDs</b><span>{ids(retry.queryIds)}</span></div>
          {!retryApproved && <div><b>Next step</b><span>Review the exact retry payload and record the Owner decision below.</span></div>}
        </div>
        {["submitted", "reviewed"].includes(approvalStatus(retry.disclosure.approval_status)) && <div className="tia-research-controls">
          <button className="refresh" onClick={() => void decideDisclosure(retry.disclosure.approval_request_id, true)} disabled={actionLoading}>
            Approve exact retry disclosure
          </button>
          <button className="text-button" onClick={() => void decideDisclosure(retry.disclosure.approval_request_id, false)} disabled={actionLoading || !decisionReason.trim()}>
            Reject retry disclosure
          </button>
        </div>}
        {retry.disclosure.additional_provider_preparations?.map(item =>
          ["submitted", "reviewed"].includes(approvalStatus(item.approval_status)) && <div className="tia-research-controls" key={item.approval_request_id}>
            <span className="coverage-boundary">Fallback {item.provider_id} uses the same exact retry query subset.</span>
            <button className="refresh" onClick={() => void decideDisclosure(item.approval_request_id, true)} disabled={actionLoading}>
              Approve fallback retry
            </button>
            <button className="text-button" onClick={() => void decideDisclosure(item.approval_request_id, false)} disabled={actionLoading || !decisionReason.trim()}>
              Reject fallback retry
            </button>
          </div>)}
      </>}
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
