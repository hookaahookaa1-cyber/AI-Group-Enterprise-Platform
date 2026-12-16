import { FormEvent, useEffect, useState } from "react";
import {
  tiaCommercialApi, TIAEvidenceRecord, TIARFQRecord, TIAVerificationRecord,
} from "./api";
import TIAOfferAnalysisWorkflow from "./TIAOfferAnalysisWorkflow";

const split = (value: string) => value.split(",").map(item => item.trim()).filter(Boolean);

type Props = {
  requestId: string;
  counterpartyId: string;
  groupId: string;
  companyId: string | null;
  businessId: string;
  counterpartyName: string;
};

export default function TIACommercialWorkflow(props: Props) {
  const [evidence, setEvidence] = useState<TIAEvidenceRecord[]>([]);
  const [verifications, setVerifications] = useState<TIAVerificationRecord[]>([]);
  const [selectedEvidence, setSelectedEvidence] = useState<string[]>([]);
  const [claimKey, setClaimKey] = useState("legal_identity");
  const [sourceUrl, setSourceUrl] = useState("");
  const [sourceName, setSourceName] = useState("");
  const [observation, setObservation] = useState("");
  const [polarity, setPolarity] = useState<"supports" | "contradicts" | "neutral">("neutral");
  const [criterion, setCriterion] = useState("legal_identity");
  const [outcome, setOutcome] = useState<"confirmed" | "not_confirmed" | "inconclusive">("inconclusive");
  const [rationale, setRationale] = useState("");
  const [rfqSubject, setRfqSubject] = useState(`Request for quotation — ${props.requestId}`);
  const [rfqBody, setRfqBody] = useState("");
  const [quantity, setQuantity] = useState("");
  const [deliveryTerms, setDeliveryTerms] = useState("");
  const [destinationPort, setDestinationPort] = useState("");
  const [requestedDocuments, setRequestedDocuments] = useState("company profile, product specification, certificate of analysis");
  const [rfq, setRfq] = useState<TIARFQRecord | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refreshRecords() {
    setLoading(true); setError("");
    try {
      const [evidenceResult, verificationResult] = await Promise.all([
        tiaCommercialApi.listEvidence(props.counterpartyId, props.businessId),
        tiaCommercialApi.listVerifications(props.counterpartyId, props.businessId),
      ]);
      setEvidence(evidenceResult.items);
      setVerifications(verificationResult.items);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load counterparty evidence and verification.");
    } finally { setLoading(false); }
  }

  useEffect(() => { void refreshRecords(); }, [props.counterpartyId, props.businessId]);

  async function addEvidence(event: FormEvent) {
    event.preventDefault();
    if (!claimKey.trim() || !sourceUrl.trim() || !sourceName.trim() || !observation.trim()) return;
    let parsed: URL;
    try { parsed = new URL(sourceUrl); } catch { setError("Enter a valid HTTP(S) source URL."); return; }
    if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
      setError("Evidence sources must use HTTP or HTTPS.");
      return;
    }
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaCommercialApi.addEvidence({
        scope: { group_id: props.groupId, company_id: props.companyId, business_id: props.businessId },
        subject_type: "counterparty", subject_id: props.counterpartyId,
        claim_key: claimKey.trim(), source_url: parsed.toString(), source_name: sourceName.trim(),
        collected_at: new Date().toISOString(), observation: observation.trim(), polarity,
      });
      setEvidence(current => [item, ...current]);
      setSelectedEvidence(current => [...new Set([...current, item.evidence_id])]);
      setClaimKey("legal_identity"); setSourceUrl(""); setSourceName(""); setObservation("");
      setNotice(`Evidence recorded: ${item.evidence_id}`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record evidence.");
    } finally { setLoading(false); }
  }

  async function recordVerification(event: FormEvent) {
    event.preventDefault();
    if (!criterion.trim() || !rationale.trim()) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaCommercialApi.recordVerification(props.counterpartyId, props.businessId, {
        criterion_key: criterion.trim(), outcome, evidence_ids: selectedEvidence, rationale: rationale.trim(),
      });
      setVerifications(current => [item, ...current]);
      setRationale("");
      setNotice(`Verification recorded: ${item.check_id} · ${item.outcome}`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record verification.");
    } finally { setLoading(false); }
  }

  async function createRFQ(event: FormEvent) {
    event.preventDefault();
    if (!rfqSubject.trim() || !rfqBody.trim() || !quantity.trim() || !deliveryTerms.trim() || !destinationPort.trim()) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaCommercialApi.createRFQ({
        scope: { group_id: props.groupId, company_id: props.companyId, business_id: props.businessId },
        request_id: props.requestId, counterparty_id: props.counterpartyId,
        subject: rfqSubject.trim(), body: rfqBody.trim(), requested_quantity_tonnes: quantity.trim(),
        requested_delivery_terms: deliveryTerms.trim(), destination_port: destinationPort.trim(),
        requested_documents: split(requestedDocuments),
      });
      setRfq(item);
      setNotice(`RFQ draft created: ${item.rfq_id}. It has not been sent.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to create RFQ draft.");
    } finally { setLoading(false); }
  }

  async function submitForApproval() {
    if (!rfq || rfq.status !== "draft") return;
    if (!window.confirm("Submit this RFQ draft into the Foundation approval workflow? This does not send it to the counterparty.")) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const updated = await tiaCommercialApi.submitRFQForApproval(rfq.rfq_id, props.businessId);
      setRfq(updated);
      setNotice(`Approval handoff recorded: ${updated.approval_request_id ?? "request ID not returned"}. No supplier dispatch occurred.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to submit RFQ for approval.");
    } finally { setLoading(false); }
  }

  return <section className="tia-commercial-workflow">
    <div className="section-heading">
      <div><h2>Counterparty evidence & approval handoff</h2><p>{props.counterpartyName} · {props.counterpartyId}</p></div>
      <button className="text-button" onClick={() => void refreshRecords()} disabled={loading}>Refresh evidence</button>
    </div>
    <div className="coverage-boundary">Evidence recording and verification are internal, evidence-linked actions. RFQ submission creates an approval request only; this screen has no send/dispatch action and does not contact the counterparty.</div>
    {error && <div className="error" role="alert"><b>Commercial workflow unavailable</b><span>{error}</span></div>}
    {notice && <div className="tia-success" role="status">{notice}</div>}
    <div className="tia-commercial-grid">
      <div>
        <div className="section-heading"><div><h2>Record source evidence</h2><p>Attach a specific claim and observation to this counterparty.</p></div></div>
        <form className="tia-intake-form" onSubmit={addEvidence}>
          <label>Claim key<input value={claimKey} onChange={event => setClaimKey(event.target.value)} required maxLength={200} /></label>
          <label>Source name<input value={sourceName} onChange={event => setSourceName(event.target.value)} required maxLength={300} /></label>
          <label>Source URL<input type="url" value={sourceUrl} onChange={event => setSourceUrl(event.target.value)} required maxLength={2048} placeholder="https://…" /></label>
          <label>Evidence polarity<select value={polarity} onChange={event => setPolarity(event.target.value as typeof polarity)}><option value="supports">Supports</option><option value="contradicts">Contradicts</option><option value="neutral">Neutral</option></select></label>
          <label className="tia-full-field">Observed information<textarea value={observation} onChange={event => setObservation(event.target.value)} required maxLength={10000} rows={4} /></label>
          <button className="refresh" type="submit" disabled={loading || !sourceUrl.trim() || !sourceName.trim() || !observation.trim()}>Record evidence</button>
        </form>
        <div className="section-heading"><div><h2>Evidence register</h2><p>{evidence.length} evidence record(s).</p></div></div>
        {!evidence.length ? <div className="empty">No evidence records are available for this counterparty.</div> :
          <div className="tia-evidence-list">{evidence.map(item => <label className="tia-evidence-item" key={item.evidence_id}>
            <input type="checkbox" checked={selectedEvidence.includes(item.evidence_id)} onChange={event => setSelectedEvidence(current => event.target.checked ? [...current, item.evidence_id] : current.filter(id => id !== item.evidence_id))} />
            <span><b>{item.claim_key}</b><small>{item.evidence_id} · {item.polarity} · {item.source_name}</small><small>{item.observation}</small></span>
          </label>)}</div>}
      </div>
      <div>
        <div className="section-heading"><div><h2>Verification check</h2><p>Record a criterion-specific assessment with selected evidence.</p></div></div>
        <form className="tia-intake-form" onSubmit={recordVerification}>
          <label>Criterion key<input value={criterion} onChange={event => setCriterion(event.target.value)} required maxLength={200} /></label>
          <label>Outcome<select value={outcome} onChange={event => setOutcome(event.target.value as typeof outcome)}><option value="confirmed">Confirmed</option><option value="not_confirmed">Not confirmed</option><option value="inconclusive">Inconclusive</option></select></label>
          <label className="tia-full-field">Rationale<textarea value={rationale} onChange={event => setRationale(event.target.value)} required maxLength={5000} rows={3} /></label>
          <p className="tia-selection-note">Selected evidence: {selectedEvidence.length ? selectedEvidence.join(", ") : "None selected"}.</p>
          <button className="refresh" type="submit" disabled={loading || !criterion.trim() || !rationale.trim()}>Record verification</button>
        </form>
        <div className="section-heading"><div><h2>Verification history</h2><p>{verifications.length} recorded check(s).</p></div></div>
        {!verifications.length ? <div className="empty">No verification checks recorded.</div> :
          <div className="tia-evidence-list">{verifications.map(item => <article className="tia-evidence-item" key={item.check_id}>
            <span><b>{item.criterion_key} · {item.outcome}</b><small>{item.check_id} · Evidence: {item.evidence_ids.join(", ") || "None"}</small><small>{item.rationale}</small></span>
          </article>)}</div>}
      </div>
    </div>
    <div className="tia-detail">
      <div className="section-heading"><div><h2>RFQ draft & approval</h2><p>Create a request for quotation draft, then hand it to Foundation for approval. No dispatch operation is exposed.</p></div>{rfq && <span className="pill">{rfq.status}</span>}</div>
      <form className="tia-intake-form" onSubmit={createRFQ}>
        <label>RFQ subject<input value={rfqSubject} onChange={event => setRfqSubject(event.target.value)} required maxLength={500} /></label>
        <label>Requested quantity (tonnes)<input type="number" min="0.000001" step="any" value={quantity} onChange={event => setQuantity(event.target.value)} required /></label>
        <label>Delivery terms<input value={deliveryTerms} onChange={event => setDeliveryTerms(event.target.value)} required maxLength={300} placeholder="e.g. CIF Shanghai" /></label>
        <label>Destination port<input value={destinationPort} onChange={event => setDestinationPort(event.target.value)} required maxLength={200} /></label>
        <label className="tia-full-field">Requested documents<input value={requestedDocuments} onChange={event => setRequestedDocuments(event.target.value)} placeholder="Company profile, specification, COA" /></label>
        <label className="tia-full-field">RFQ body<textarea value={rfqBody} onChange={event => setRfqBody(event.target.value)} required maxLength={30000} rows={5} /></label>
        <button className="refresh" type="submit" disabled={loading || !rfqSubject.trim() || !rfqBody.trim() || !quantity.trim() || !deliveryTerms.trim() || !destinationPort.trim()}>Save RFQ draft</button>
      </form>
      {rfq && <div className="tia-rfq-state">
        <div><b>{rfq.rfq_id}</b><small>{rfq.subject} · {rfq.requested_quantity_tonnes} tonnes · {rfq.destination_port}</small><small>Status: {rfq.status} · Approval request: {rfq.approval_request_id || "Not submitted"}</small></div>
        {rfq.status === "draft" && <button className="refresh" onClick={() => void submitForApproval()} disabled={loading}>Submit for approval</button>}
      </div>}
    </div>
    <TIAOfferAnalysisWorkflow
      requestId={props.requestId} counterpartyId={props.counterpartyId}
      groupId={props.groupId} companyId={props.companyId} businessId={props.businessId}
      evidence={evidence}
    />
  </section>;
}
