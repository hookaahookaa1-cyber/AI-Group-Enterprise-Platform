import { useCallback, useEffect, useMemo, useState } from "react";
import { api, Candidate, Evaluation } from "./api";

type Tab = "overview" | "catalog" | "evaluations";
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const [catalog, history] = await Promise.all([api.candidates(), api.evaluations()]);
      setCandidates(catalog.items); setEvaluations(history.items);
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
      {(["overview", "catalog", "evaluations"] as Tab[]).map(item =>
        <button key={item} className={tab === item ? "nav active" : "nav"} onClick={() => { setTab(item); setFilter(""); }}>
          <span>{item === "overview" ? "◫" : item === "catalog" ? "◇" : "▤"}</span>
          {item === "overview" ? "Overview" : item === "catalog" ? "Model catalogue" : "Evaluation history"}
        </button>)}
      <div className="sidebar-foot"><span className="status-dot" /> Read-only research view</div>
    </aside>
    <main className="main">
      <header className="topbar"><div><span className="eyebrow">AI GROUP / MODEL INTELLIGENCE</span><h1>{tab === "overview" ? "Model overview" : tab === "catalog" ? "Model catalogue" : "Evaluation history"}</h1></div>
        <button className="refresh" onClick={() => void refresh()} disabled={loading}>↻ <span>{loading ? "Refreshing" : "Refresh data"}</span></button>
      </header>
      <div className="notice"><b>Governance boundary</b><span>This workspace displays research and evaluation records only. It does not activate providers, change routing, or authorize spending.</span></div>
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
          <div className="section-heading"><div><h2>Recent evaluations</h2><p>Latest archived synthetic benchmark results</p></div><button className="text-button" onClick={() => setTab("evaluations")}>View history →</button></div>
          <EvaluationTable items={evaluations.slice(0, 5)} />
          <div className="section-heading"><div><h2>Candidate models</h2><p>Evidence-backed research records</p></div><button className="text-button" onClick={() => setTab("catalog")}>View catalogue →</button></div>
          <CandidateTable items={candidates.slice(0, 5)} />
        </section>}
        {tab === "catalog" && <section><div className="toolbar"><div><h2>Candidate registry</h2><p>Unknown facts remain explicitly unverified.</p></div><input aria-label="Filter candidates" placeholder="Filter provider or model…" value={filter} onChange={e => setFilter(e.target.value)} /></div><CandidateTable items={visibleCandidates} /></section>}
        {tab === "evaluations" && <section><div className="toolbar"><div><h2>Archived benchmark reports</h2><p>Compare accuracy, evidence discipline, latency and estimated cost.</p></div><input aria-label="Filter evaluations" placeholder="Filter provider, model, dataset…" value={filter} onChange={e => setFilter(e.target.value)} /></div><EvaluationTable items={visibleEvaluations} /></section>}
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
