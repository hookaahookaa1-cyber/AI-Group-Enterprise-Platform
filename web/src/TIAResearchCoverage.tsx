import { FormEvent, useState } from "react";
import { api, TIAResearchCoverageResponse } from "./api";

export default function TIAResearchCoverage() {
  const [requestId, setRequestId] = useState("");
  const [businessId, setBusinessId] = useState("");
  const [assessment, setAssessment] = useState<TIAResearchCoverageResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const request = requestId.trim();
    const business = businessId.trim();
    if (!request || !business) return;
    setLoading(true);
    setError("");
    setAssessment(null);
    try {
      setAssessment(await api.researchCoverage(request, business));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to read TIA research coverage.");
    } finally {
      setLoading(false);
    }
  }

  return <section>
    <div className="section-heading">
      <div><h2>Research coverage assessment</h2><p>Read the approved D03 coverage references associated with one exact TIA request.</p></div>
      <span className="pill">Read only</span>
    </div>
    <form className="coverage-query" onSubmit={submit}>
      <label>Trade request ID
        <input aria-label="Trade request ID" value={requestId} onChange={event => setRequestId(event.target.value)} placeholder="REQ-…" required maxLength={128} />
      </label>
      <label>Business ID
        <input aria-label="Business ID" value={businessId} onChange={event => setBusinessId(event.target.value)} placeholder="BUS-…" required maxLength={128} />
      </label>
      <button className="refresh" type="submit" disabled={loading || !requestId.trim() || !businessId.trim()}>
        {loading ? "Loading…" : "Load coverage"}
      </button>
    </form>
    <p className="coverage-boundary">This view does not select sources, create research projects, persist a TIA plan, contact suppliers, or establish legal, licensing, certification, customs, or commercial eligibility.</p>
    {loading && <div className="loading">Loading authorized D03 coverage evidence…</div>}
    {error && <div className="error" role="alert"><b>Coverage unavailable</b><span>{error}</span></div>}
    {assessment && <>
      <div className="coverage-summary">
        <div><span className="eyebrow">REQUEST</span><strong>{assessment.request_id} · v{assessment.request_version}</strong></div>
        <div><span className="eyebrow">ASSESSMENT</span><strong className="unknown-state">{assessment.outcome.toUpperCase()}</strong></div>
        <div><span className="eyebrow">READ COMPLETENESS</span><strong>{assessment.read_complete ? "Complete read" : "Incomplete / unknown"}</strong></div>
        <div><span className="eyebrow">SCOPE</span><strong>{assessment.scope.group_id} / {assessment.scope.company_id} / {assessment.scope.business_id}</strong></div>
        <div><span className="eyebrow">OPERATIONAL STATE</span><strong>{assessment.is_blocked ? "Blocked by gaps" : "No blocking gaps"}</strong></div>
      </div>
      <div className="section-heading"><div><h2>Coverage requirements</h2><p>Selectors derived from the request; they are not proof of source coverage.</p></div><span className="pill unknown">UNKNOWN</span></div>
      {assessment.requirements.length ? <div className="table-wrap"><table className="coverage-table"><thead><tr><th>Geography role</th><th>Country</th><th>Product</th><th>Coverage state</th><th>Source IDs</th></tr></thead>
        <tbody>{assessment.requirements.map((item, index) => <tr key={`${item.geography_role}-${item.country}-${index}`}><td>{item.geography_role}</td><td>{item.country}</td><td>{item.product}</td><td><span className="pill unknown">{item.coverage_state.toUpperCase()}</span></td><td>{item.source_ids.length ? item.source_ids.join(", ") : "None"}</td></tr>)}</tbody>
      </table></div> : <div className="empty">No explicit country/product research requirements were supplied on this request.</div>}
      <div className="section-heading"><div><h2>Approved source evidence</h2><p>Source-version-bound assertions returned by the D03 read path.</p></div><span className="pill">{assessment.source_coverage.length} source(s)</span></div>
      {assessment.source_coverage.length ? assessment.source_coverage.map(source => <article className="coverage-source" key={`${source.source_id}-${source.source_version}`}>
        <div className="coverage-source-head"><div><strong>{source.source_id} · v{source.source_version}</strong><small>{source.trust_tier} · {source.permitted_use}</small></div><span className="pill">{source.assertions.length} assertion(s)</span></div>
        {source.assertions.map(assertion => <div className="coverage-assertion" key={assertion.assertion_id}>
          <div><b>{assertion.dimension}</b><span className="pill">{assertion.coverage_disposition.toUpperCase()}</span></div>
          <p>{assertion.claim_label}</p>
          <small>Freshness: {assertion.freshness_state} · Status: {assertion.status} · Evidence: {assertion.evidence_refs.join(", ")}</small>
          {assertion.limitations && <small>Limitations: {assertion.limitations}</small>}
          {assertion.canonical_ref && <small>Canonical reference: {assertion.canonical_ref}</small>}
        </div>)}
      </article>) : <div className="empty">No approved source-coverage assertions were returned. This is not evidence of NO_MATCH.</div>}
      {(assessment.blocking_gaps.length > 0 || assessment.gap_codes.length > 0) && <div className="coverage-gaps">
        <h2>Blocking gaps</h2>
        {assessment.blocking_gaps.map((gap, index) => <p key={index}>{gap}</p>)}
        {assessment.gap_codes.length > 0 && <small>Codes: {assessment.gap_codes.join(", ")}</small>}
      </div>}
      <div className="coverage-footnote">Selected source IDs: {assessment.selected_source_ids.length ? assessment.selected_source_ids.join(", ") : "None"} · No source selection or match decision is made by this view.</div>
    </>}
  </section>;
}
