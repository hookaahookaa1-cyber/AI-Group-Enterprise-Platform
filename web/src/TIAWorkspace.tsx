import { FormEvent, useState } from "react";
import {
  tiaApi, TIADiscoveryCandidate, TIAProductRequirementsAssessment,
  TIAProductRequirementsStage, TIATradeRequest, TIATradeRequestInput,
} from "./api";
import TIACommercialWorkflow from "./TIACommercialWorkflow";
import TIAResearchRunHistory from "./TIAResearchRunHistory";

const split = (value: string) => value.split(",").map(item => item.trim()).filter(Boolean);
const safeHttpUrl = (value: string) => {
  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:" ? url.toString() : null;
  } catch { return null; }
};

export default function TIAWorkspace() {
  const [groupId, setGroupId] = useState("");
  const [companyId, setCompanyId] = useState("");
  const [businessId, setBusinessId] = useState("");
  const [requests, setRequests] = useState<TIATradeRequest[]>([]);
  const [selected, setSelected] = useState<TIATradeRequest | null>(null);
  const [discovery, setDiscovery] = useState<TIADiscoveryCandidate[]>([]);
  const [productAssessment, setProductAssessment] = useState<TIAProductRequirementsAssessment | null>(null);
  const [assessmentStage, setAssessmentStage] = useState<TIAProductRequirementsStage>("product_matching");
  const [assessmentLoading, setAssessmentLoading] = useState(false);
  const [assessmentError, setAssessmentError] = useState("");
  const [counterpartyId, setCounterpartyId] = useState<string | null>(null);
  const [counterpartyName, setCounterpartyName] = useState("");
  const [title, setTitle] = useState("");
  const [productName, setProductName] = useState("");
  const [grade, setGrade] = useState("");
  const [tradeType, setTradeType] = useState<TIATradeRequestInput["trade_type"]>("cross_trade");
  const [buyerMode, setBuyerMode] = useState<TIATradeRequestInput["buyer_mode"]>("buyer_first");
  const [supplierCountries, setSupplierCountries] = useState("");
  const [originCountries, setOriginCountries] = useState("");
  const [targetCountries, setTargetCountries] = useState("");
  const [transitCountries, setTransitCountries] = useState("");
  const [buyerCountry, setBuyerCountry] = useState("");
  const [destinationCountry, setDestinationCountry] = useState("");
  const [destinationPorts, setDestinationPorts] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadRequests(event?: FormEvent) {
    event?.preventDefault();
    const business = businessId.trim();
    if (!business) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const result = await tiaApi.requests(business);
      setRequests(result.items);
      if (selected && !result.items.some(item => item.request_id === selected.request_id)) {
        setSelected(null); setDiscovery([]); setProductAssessment(null); setAssessmentError("");
        setCounterpartyId(null); setCounterpartyName("");
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load TIA requests.");
    } finally { setLoading(false); }
  }

  async function createRequest(event: FormEvent) {
    event.preventDefault();
    if (!groupId.trim() || !businessId.trim() || !title.trim() || !productName.trim()) return;
    setLoading(true); setError(""); setNotice("");
    const payload: TIATradeRequestInput = {
      scope: { group_id: groupId.trim(), company_id: companyId.trim() || null, business_id: businessId.trim() },
      title: title.trim(), buyer_mode: buyerMode,
      product: { product_name: productName.trim(), grade_or_intended_use: grade.trim() || null },
      trade_type: tradeType, supplier_countries: split(supplierCountries),
      origin_countries: split(originCountries), target_countries: split(targetCountries),
      transit_countries: split(transitCountries),
      buyer_country: buyerCountry.trim() || null,
      destination_country: destinationCountry.trim() || null,
      destination_ports: split(destinationPorts),
    };
    try {
      const created = await tiaApi.createRequest(payload);
      setTitle(""); setProductName(""); setGrade(""); setBuyerMode("buyer_first"); setSupplierCountries("");
      setOriginCountries(""); setTargetCountries(""); setTransitCountries("");
      setBuyerCountry(""); setDestinationCountry(""); setDestinationPorts("");
      setSelected(created); setDiscovery([]); setProductAssessment(null); setAssessmentError("");
      setCounterpartyId(null); setCounterpartyName("");
      const result = await tiaApi.requests(businessId.trim());
      setRequests(result.items);
      setNotice(`Request ${created.request_id} created in Foundation-authorized Business scope.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to create the TIA request.");
    } finally { setLoading(false); }
  }

  async function loadProductAssessment(item: TIATradeRequest, stage: TIAProductRequirementsStage) {
    setAssessmentStage(stage);
    setAssessmentLoading(true);
    setAssessmentError("");
    try {
      setProductAssessment(await tiaApi.productRequirements(item.request_id, item.scope.business_id, stage));
    } catch (reason) {
      setProductAssessment(null);
      setAssessmentError(reason instanceof Error ? reason.message : "Unable to assess product requirements.");
    } finally { setAssessmentLoading(false); }
  }

  async function openRequest(item: TIATradeRequest) {
    setSelected(item); setDiscovery([]); setProductAssessment(null);
    setAssessmentStage("product_matching"); setAssessmentError("");
    setCounterpartyId(null); setCounterpartyName(""); setError(""); setNotice("");
    setLoading(true);
    setAssessmentLoading(true);
    const [candidateResult, assessmentResult] = await Promise.allSettled([
      tiaApi.discoveryCandidates(item.request_id, item.scope.business_id),
      tiaApi.productRequirements(item.request_id, item.scope.business_id, "product_matching"),
    ]);
    if (candidateResult.status === "fulfilled") {
      setDiscovery(candidateResult.value.items);
    } else {
      const reason = candidateResult.reason;
      setError(reason instanceof Error ? reason.message : "Unable to load discovery candidates.");
    }
    if (assessmentResult.status === "fulfilled") {
      setProductAssessment(assessmentResult.value);
    } else {
      const reason = assessmentResult.reason;
      setAssessmentError(reason instanceof Error ? reason.message : "Unable to assess product requirements.");
    }
    setAssessmentLoading(false);
    setLoading(false);
  }

  async function decide(item: TIADiscoveryCandidate, decision: "accept" | "reject") {
    if (decision === "accept" && !window.confirm(`Accept ${item.legal_name} and promote it to a counterparty in this Business scope?`)) return;
    if (decision === "reject" && !window.confirm(`Reject discovery candidate ${item.legal_name}?`)) return;
    if (!selected) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const result = await tiaApi.decideCandidate(selected.request_id, item.candidate_id, selected.scope.business_id, decision);
      setDiscovery(current => current.map(candidate => candidate.candidate_id === item.candidate_id
        ? { ...candidate, status: result.status } : candidate));
      if (decision === "accept" && result.counterparty_id) {
        setCounterpartyId(result.counterparty_id);
        setCounterpartyName(item.legal_name);
      }
      setNotice(decision === "accept"
        ? `Candidate accepted. Counterparty: ${result.counterparty_id ?? "not returned"}.`
        : "Candidate rejected.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record the candidate decision.");
    } finally { setLoading(false); }
  }

  return <section className="tia-workspace">
    <div className="section-heading">
      <div><h2>Trade request workspace</h2><p>Manage requests and review discovery candidates through existing Foundation-authorized TIA APIs.</p></div>
      <span className="pill">Scoped operations</span>
    </div>
    <div className="coverage-boundary">No live research provider, supplier contact, RFQ dispatch, offer acceptance, legal clearance, or production activation is performed here. Candidate acceptance promotes a counterparty and is an audited business action.</div>
    <form className="tia-scope-form" onSubmit={loadRequests}>
      <label>Group ID<input value={groupId} onChange={event => setGroupId(event.target.value)} required maxLength={128} placeholder="GRP-…" /></label>
      <label>Company ID (optional)<input value={companyId} onChange={event => setCompanyId(event.target.value)} maxLength={128} placeholder="CO-…" /></label>
      <label>Business ID<input value={businessId} onChange={event => setBusinessId(event.target.value)} required maxLength={128} placeholder="BUS-…" /></label>
      <button className="refresh" type="submit" disabled={loading || !businessId.trim()}>Load requests</button>
    </form>
    {error && <div className="error" role="alert"><b>TIA action unavailable</b><span>{error}</span></div>}
    {notice && <div className="tia-success" role="status">{notice}</div>}
    <div className="tia-workspace-grid">
      <div>
        <div className="section-heading"><div><h2>New trade request</h2><p>Intake only; incomplete commercial requirements remain open.</p></div></div>
        <form className="tia-intake-form" onSubmit={createRequest}>
          <label>Request title<input value={title} onChange={event => setTitle(event.target.value)} required maxLength={300} /></label>
          <label>Product / service<input value={productName} onChange={event => setProductName(event.target.value)} required maxLength={300} placeholder="Crude Fish Oil" /></label>
          <label>Grade / intended use<input value={grade} onChange={event => setGrade(event.target.value)} maxLength={500} placeholder="Optional — can be clarified later" /></label>
          <label>Trade type<select value={tradeType} onChange={event => setTradeType(event.target.value as TIATradeRequestInput["trade_type"])}><option value="cross_trade">Cross trade</option><option value="export">Export</option><option value="import">Import</option><option value="unspecified">Unspecified</option></select></label>
          <label>Commercial direction<select value={buyerMode} onChange={event => setBuyerMode(event.target.value as TIATradeRequestInput["buyer_mode"])}><option value="buyer_first">Buyer first — find suppliers</option><option value="seller_first">Seller first — find buyers</option><option value="balanced">Balanced — assess both sides</option></select></label>
          <label>Supplier countries<input value={supplierCountries} onChange={event => setSupplierCountries(event.target.value)} placeholder="Peru, Morocco, Mauritania" /></label>
          <label>Origin countries<input value={originCountries} onChange={event => setOriginCountries(event.target.value)} placeholder="Separate from supplier role" /></label>
          <label>Target markets<input value={targetCountries} onChange={event => setTargetCountries(event.target.value)} placeholder="Separate from buyer role" /></label>
          <label>Transit countries<input value={transitCountries} onChange={event => setTransitCountries(event.target.value)} placeholder="Only if explicitly specified" /></label>
          <label>Buyer country<input value={buyerCountry} onChange={event => setBuyerCountry(event.target.value)} placeholder="China" /></label>
          <label>Destination country<input value={destinationCountry} onChange={event => setDestinationCountry(event.target.value)} placeholder="China" /></label>
          <label>Destination ports<input value={destinationPorts} onChange={event => setDestinationPorts(event.target.value)} placeholder="Shenzhen, Shanghai" /></label>
          <button className="refresh" type="submit" disabled={loading || !groupId.trim() || !businessId.trim() || !title.trim() || !productName.trim()}>Create request</button>
        </form>
      </div>
      <div>
        <div className="section-heading"><div><h2>Requests in scope</h2><p>{requests.length} record(s) returned for this Business.</p></div><button className="text-button" onClick={() => void loadRequests()} disabled={loading || !businessId.trim()}>Refresh</button></div>
        {loading && <div className="loading">Loading TIA records…</div>}
        {!loading && !requests.length && <div className="empty">Load an authorized Business scope to see its trade requests.</div>}
        <div className="tia-request-list">{requests.map(item => <button key={item.request_id} className={selected?.request_id === item.request_id ? "tia-request-card selected" : "tia-request-card"} onClick={() => void openRequest(item)}>
          <span className="tia-request-card-top"><b>{item.title}</b><span className="pill">{item.status}</span></span>
          <small>{item.request_id} · {item.product.product_name}</small>
          <small>{item.trade_type} · {item.buyer_mode.replace("_", " ")} · v{item.version} · {item.scope.business_id}</small>
        </button>)}</div>
      </div>
    </div>
    {selected && <div className="tia-detail">
      <div className="section-heading"><div><h2>Discovery review</h2><p>{selected.request_id} · {selected.product.product_name} · {selected.scope.group_id} / {selected.scope.business_id}</p></div><span className="pill">{discovery.length} candidate(s)</span></div>
      <div className="tia-request-facts">
        <span>Supplier countries: {selected.supplier_countries.join(", ") || "Not specified"}</span>
        <span>Buyer: {selected.buyer_country || "Not specified"}</span>
        <span>Destination: {selected.destination_country || "Not specified"}</span>
        <span>Ports: {selected.destination_ports.join(", ") || "Not specified"}</span>
        <span>Open questions: {selected.completeness.open_questions.length}</span>
      </div>
      <TIAResearchRunHistory
        requestId={selected.request_id} businessId={selected.scope.business_id}
        requestVersion={selected.version}
      />
      <section className="tia-product-requirements" aria-labelledby="tia-product-requirements-heading">
        <div className="section-heading">
          <div>
            <h2 id="tia-product-requirements-heading">Progressive product requirements</h2>
            <p>Read-only product-family assessment. Operational module readiness is assessed separately.</p>
          </div>
          <span className="pill">Read only</span>
        </div>
        <div className="tia-assessment-controls">
          <label htmlFor="tia-assessment-stage">Assessment stage</label>
          <select
            id="tia-assessment-stage"
            value={assessmentStage}
            disabled={assessmentLoading}
            onChange={event => void loadProductAssessment(
              selected, event.target.value as TIAProductRequirementsStage,
            )}
          >
            <option value="initial_discovery">Initial discovery</option>
            <option value="product_matching">Product matching</option>
            <option value="commercial_qualification">Commercial qualification</option>
          </select>
        </div>
        {assessmentLoading && <div className="loading">Assessing product requirements…</div>}
        {assessmentError && <div className="error" role="alert"><b>Assessment unavailable</b><span>{assessmentError}</span></div>}
        {productAssessment && <div className="tia-assessment-results" aria-live="polite">
          <div className="tia-assessment-summary">
            <span>Product family: <b>{productAssessment.product_family}</b></span>
            <span>Request version: <b>v{productAssessment.request_version}</b></span>
            <span className="pill">{productAssessment.is_ready_for_stage ? "Ready for stage" : "Missing information"}</span>
          </div>
          <div className="tia-assessment-lists">
            <div className="tia-assessment-list">
              <h3>Missing fields</h3>
              {productAssessment.missing_fields.length
                ? <ul>{productAssessment.missing_fields.map(field => <li key={field}>{field}</li>)}</ul>
                : <p>No missing fields for this stage were identified.</p>}
            </div>
            <div className="tia-assessment-list">
              <h3>Clarification questions</h3>
              {productAssessment.clarification_questions.length
                ? <ul>{productAssessment.clarification_questions.map(question => <li key={question}>{question}</li>)}</ul>
                : <p>No clarification questions for this stage.</p>}
            </div>
          </div>
          <p className="coverage-boundary">This assessment does not edit the request or infer product classifications, specifications, origin, customs codes or regulatory eligibility.</p>
        </div>}
      </section>
      {!discovery.length ? <div className="empty">No discovery candidates are available for this request. No live discovery is initiated by this view.</div> :
        <div className="table-wrap"><table className="tia-candidate-table"><thead><tr><th>Candidate</th><th>Country / roles</th><th>Source</th><th>Status</th><th>Review</th></tr></thead><tbody>
          {discovery.map(item => <tr key={item.candidate_id}>
            <td><b>{item.legal_name}</b><small>{item.candidate_id}</small></td>
            <td>{item.country}<small>{item.roles.join(", ")}</small></td>
            <td>{safeHttpUrl(item.source_url) ? <a href={safeHttpUrl(item.source_url) ?? undefined} target="_blank" rel="noopener noreferrer">{item.source_name}</a> : item.source_name}</td>
            <td><span className="pill">{item.status}</span></td>
            <td>{item.status.toLowerCase() === "pending" || item.status.toLowerCase() === "discovered"
              ? <div className="tia-actions"><button className="text-button" disabled={loading} onClick={() => void decide(item, "accept")}>Accept</button><button className="text-button" disabled={loading} onClick={() => void decide(item, "reject")}>Reject</button></div>
              : "Decision recorded"}</td>
          </tr>)}
        </tbody></table></div>}
    </div>}
    {selected && counterpartyId && <TIACommercialWorkflow
      requestId={selected.request_id} counterpartyId={counterpartyId}
      groupId={selected.scope.group_id} companyId={selected.scope.company_id}
      businessId={selected.scope.business_id} counterpartyName={counterpartyName}
    />}
  </section>;
}
