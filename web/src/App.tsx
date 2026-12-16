import { useCallback, useEffect, useMemo, useState } from "react";
import { api, Candidate, Evaluation, RecommendationReport } from "./api";
import TIAResearchCoverage from "./TIAResearchCoverage";
import TIAWorkspace from "./TIAWorkspace";

type Tab = "overview" | "catalog" | "evaluations" | "tia-research" | "tia-workspace";
const percent = (value: string) => `${(Number(value) * 100).toFixed(1)}%`;
const money = (value: string) => `$${Number(value).toFixed(4)}`;
const date = (value: string | null) => value ? new Date(value).toLocaleString() : "Not verified";

function Metric({ label, value, detail }: { label: string; value: string; detail: string }) {
  return <article className="metric"><span>{label}</span><strong>{value}</strong><small>{detail}</small></article>;
}

export default function App() {
  const [tab, setTab] = useState<Tab>("overview");
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [evaluations, setEvaluations] = useState<Evaluation[]>([]);
  const [recommendations, setRecommendations] = useState<RecommendationReport | null>(null);
  const [recommendationNote, setRecommendationNote] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true); setError(""); setRecommendationNote("");
    try {
      const [catalog, history] = await Promise.all([api.candidates(), api.evaluations()]);
      setCandidates(catalog.items); setEvaluations(history.items);
      setRecommendations(null);
      const datasetVersion = history.items[0]?.dataset_version;
      if (datasetVersion) {
        try {
          setRecommendations(await api.recommendations(datasetVersion));
        } catch (reason) {
          setRecommendationNote(reason instanceof Error ? reason.message : "Recommendations are not available.");
        }
      } else {
        setRecommendationNote("No archived benchmark dataset is available yet.");
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load model management data.");
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const latest = useMemo(() => evaluations[0], [evaluations]);
  const visibleCandidates = candidates.filter(item =>
    `${item.provider_id} ${item.model_id} ${item.status}`.toLowerCase().includes(filter.toLowerCase()));
  const visibleEvaluations = evaluations.filter(item =>
    `${item.provider_id} ${item.model_id} ${item.dataset_version}`.toLowerCase().includes(filter.toLowerCase()));

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">AG</span><div><b>AI GROUP</b><small>OWNER CONSOLE</small></div></div>
      <div className="nav-label">MANAGEMENT</div>
      {(["overview", "catalog", "evaluations", "tia-research", "tia-workspace"] as Tab[]).map(item =>
        <button key={item} className={tab === item ? "nav active" : "nav"} onClick={() => { setTab(item); setFilter(""); }}>
          <span>{item === "overview" ? "◫" : item === "catalog" ? "◇" : item === "evaluations" ? "▤" : item === "tia-workspace" ? "⇄" : "⌕"}</span>
          {item === "overview" ? "Overview" : item === "catalog" ? "Model catalogue" : item === "evaluations" ? "Evaluation history" : item === "tia-workspace" ? "TIA trade workspace" : "TIA research coverage"}
        </button>)}
      <div className="sidebar-foot"><span className="status-dot" /> Session-scoped operations</div>
    </aside>
    <main className="main">
      <header className="topbar"><div><span className="eyebrow">{tab === "tia-research" || tab === "tia-workspace" ? "AI GROUP / TRADE INTELLIGENCE" : "AI GROUP / MODEL INTELLIGENCE"}</span><h1>{tab === "overview" ? "Model overview" : tab === "catalog" ? "Model catalogue" : tab === "evaluations" ? "Evaluation history" : tab === "tia-workspace" ? "TIA trade workspace" : "TIA research coverage"}</h1></div>
        {tab !== "tia-research" && tab !== "tia-workspace" && <button className="refresh" onClick={() => void refresh()} disabled={loading}>↻ <span>{loading ? "Refreshing" : "Refresh data"}</span></button>}
      </header>
      <div className="notice"><b>Governance boundary</b><span>{tab === "tia-research" ? "Read-only D03 coverage evidence for an exact TIA request and Business scope. UNKNOWN remains UNKNOWN; this view does not select sources or authorize commercial action." : tab === "tia-workspace" ? "Internal TIA request intake and candidate review under the active Foundation session and exact Business scope. No live research or supplier contact is initiated." : "This workspace displays research and evaluation records only. Recommendations are advisory; they do not activate providers, change routing, or authorize spending."}</span></div>
      {tab === "tia-research" ? <TIAResearchCoverage /> : tab === "tia-workspace" ? <TIAWorkspace /> : <>
      {error && <div className="error" role="alert"><b>Data unavailable</b><span>{error}</span><button onClick={() => void refresh()}>Try again</button></div>}
      {loading && <div className="loading">Loading authorized model data…</div>}
      {!loading && !error && <>
        {tab === "overview" && <section>
          <div className="metrics">
            <Metric label="Registered candidates" value={String(candidates.length)} detail="Current catalogue entries" />
            <Metric label="Evaluation runs" value={String(evaluations.length)} detail="Archived reports" />
            <Metric label="Latest pass rate" value={latest ? percent(latest.pass_rate) : "—"} detail={latest ? latest.model_id : "No reports yet"} />
            <Metric label="Latest p95 latency" value={latest ? `${latest.p95_latency_ms} ms` : "—"} detail="Most recent evaluation" />
          </div>
          <div className="section-heading"><div><h2>Model recommendation</h2><p>Advisory ranking from the latest archived dataset: {recommendations?.dataset_version ?? "not available"}</p></div></div>
          {recommendations?.recommendation ? <div className="recommendation-panel">
            <div className="recommendation-main">
              <span className="eyebrow">TOP ELIGIBLE CANDIDATE · {recommendations.confidence.toUpperCase()} CONFIDENCE</span>
              <h3>{recommendations.recommendation.provider_id} / {recommendations.recommendation.model_id}</h3>
              <p>Quality {percent(recommendations.recommendation.quality_score)} · p95 {recommendations.recommendation.p95_latency_ms.toLocaleString()} ms · estimated {money(recommendations.recommendation.cost_per_case)} per case</p>
              <small>Based on {recommendations.recommendation.case_count} synthetic benchmark case(s). Evaluation: {recommendations.recommendation.evaluation_id}</small>
            </div>
            <div className="recommendation-side"><b>Advisory only</b><span>No automatic model selection or provider activation.</span></div>
          </div> : <div className="empty">{recommendationNote || "No eligible model recommendation for this dataset."}</div>}
          {recommendations && recommendations.comparisons.length > 0 && <div className="table-wrap recommendation-table"><table><thead><tr><th>Candidate</th><th>Eligible</th><th>Quality</th><th>p95 latency</th><th>Est. cost / case</th><th>Assessment</th></tr></thead>
            <tbody>{recommendations.comparisons.map(item => <tr key={item.candidate_id}><td><b>{item.provider_id}</b><small>{item.model_id}</small></td><td>{item.eligible ? "Yes" : "No"}</td><td>{percent(item.quality_score)}</td><td>{item.p95_latency_ms.toLocaleString()} ms</td><td>{money(item.cost_per_case)}</td><td>{item.reasons.length ? item.reasons.join(", ") : "Meets policy"}</td></tr>)}</tbody>
          </table></div>}
          {recommendations?.limitations.map(item => <p className="recommendation-limitation" key={item}>{item}</p>)}
          <div className="section-heading"><div><h2>Recent evaluations</h2><p>Latest archived synthetic benchmark results</p></div><button className="text-button" onClick={() => setTab("evaluations")}>View history →</button></div>
          <EvaluationTable items={evaluations.slice(0, 5)} />
          <div className="section-heading"><div><h2>Candidate models</h2><p>Evidence-backed research records</p></div><button className="text-button" onClick={() => setTab("catalog")}>View catalogue →</button></div>
          <CandidateTable items={candidates.slice(0, 5)} />
        </section>}
        {tab === "catalog" && <section><div className="toolbar"><div><h2>Candidate registry</h2><p>Unknown facts remain explicitly unverified.</p></div><input aria-label="Filter candidates" placeholder="Filter provider or model…" value={filter} onChange={e => setFilter(e.target.value)} /></div><CandidateTable items={visibleCandidates} /></section>}
        {tab === "evaluations" && <section><div className="toolbar"><div><h2>Archived benchmark reports</h2><p>Compare accuracy, evidence discipline, latency and estimated cost.</p></div><input aria-label="Filter evaluations" placeholder="Filter provider, model, dataset…" value={filter} onChange={e => setFilter(e.target.value)} /></div><EvaluationTable items={visibleEvaluations} /></section>}
      </>}
      </>}
      <footer>AI Group · Owner Dashboard <span>Research data only · No provider activation</span></footer>
    </main>
  </div>;
}

function CandidateTable({ items }: { items: Candidate[] }) {
  if (!items.length) return <div className="empty">No candidate records found.</div>;
  return <div className="table-wrap"><table><thead><tr><th>Provider / model</th><th>Tier</th><th>Status</th><th>Context</th><th>Input / 1M</th><th>Output / 1M</th><th>Verified</th></tr></thead>
    <tbody>{items.map(item => <tr key={item.candidate_id}><td><b>{item.provider_id}</b><small>{item.model_id}</small></td><td><span className="pill">{item.tier}</span></td><td><span className={`pill ${item.status}`}>{item.status}</span></td><td>{item.context_window_tokens?.toLocaleString() ?? "Unknown"}</td><td>{item.input_price_per_million === null ? "Unknown" : money(item.input_price_per_million)}</td><td>{item.output_price_per_million === null ? "Unknown" : money(item.output_price_per_million)}</td><td>{date(item.last_verified_at)}</td></tr>)}</tbody>
  </table></div>;
}

function EvaluationTable({ items }: { items: Evaluation[] }) {
  if (!items.length) return <div className="empty">No evaluation reports available yet.</div>;
  return <div className="table-wrap"><table><thead><tr><th>Model</th><th>Dataset</th><th>Pass rate</th><th>Factual</th><th>Evidence</th><th>Language</th><th>p95 latency</th><th>Est. cost</th></tr></thead>
    <tbody>{items.map(item => <tr key={item.evaluation_id}><td><b>{item.provider_id}</b><small>{item.model_id}</small></td><td>{item.dataset_version}</td><td><b>{percent(item.pass_rate)}</b></td><td>{percent(item.mean_factual_accuracy)}</td><td>{percent(item.mean_evidence_discipline)}</td><td>{percent(item.mean_language_quality)}</td><td>{item.p95_latency_ms.toLocaleString()} ms</td><td>{money(item.total_estimated_cost)}</td></tr>)}</tbody>
  </table></div>;
}
