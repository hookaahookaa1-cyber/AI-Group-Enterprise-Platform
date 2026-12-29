import { FormEvent, useEffect, useState } from "react";
import {
  tiaApi, tiaCommercialApi, TIAClaimAssessmentRecord, TIACapabilityEvidenceProvenanceResponse,
  TIACapabilityFamily, TIAD03ReceiptBindingHistoryResponse, TIAEvidenceRecord, TIARFQRecord, TIAVerificationRecord,
} from "./api";
import TIAOfferAnalysisWorkflow from "./TIAOfferAnalysisWorkflow";

const split = (value: string) => value.split(",").map(item => item.trim()).filter(Boolean);
function selectedRecordsClaimSummary(records: TIAEvidenceRecord[], selectedIds: string[]) {
  const keys = [...new Set(records.filter(item => selectedIds.includes(item.evidence_id)).map(item => item.claim_key))];
  if (!selectedIds.length) return "Select evidence to assess.";
  if (keys.length !== 1) return "Selected records span multiple claims; select evidence for one claim only.";
  return `Claim assessed: ${keys[0]}.`;
}

const newAssessmentKey = () => `claim-assessment-${typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`}`;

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
  const [claimAssessments, setClaimAssessments] = useState<TIAClaimAssessmentRecord[]>([]);
  const [receiptBindingHistory, setReceiptBindingHistory] = useState<TIAD03ReceiptBindingHistoryResponse | null>(null);
  const [receiptBindingHistoryStatus, setReceiptBindingHistoryStatus] = useState<"loading" | "available" | "owner_required" | "unavailable">("loading");
  const [receiptBindingHistoryLoading, setReceiptBindingHistoryLoading] = useState(false);
  const [selectedEvidence, setSelectedEvidence] = useState<string[]>([]);
  const [claimKey, setClaimKey] = useState("legal_identity");
  const [sourceUrl, setSourceUrl] = useState("");
  const [sourceName, setSourceName] = useState("");
  const [observation, setObservation] = useState("");
  const [polarity, setPolarity] = useState<"supports" | "contradicts" | "neutral">("neutral");
  const [criterion, setCriterion] = useState("legal_identity");
  const [outcome, setOutcome] = useState<"confirmed" | "not_confirmed" | "inconclusive">("inconclusive");
  const [rationale, setRationale] = useState("");
  const [claimAssessmentClassification, setClaimAssessmentClassification] = useState<TIAClaimAssessmentRecord["classification"]>("unverified");
  const [claimAssessmentRationale, setClaimAssessmentRationale] = useState("");
  const [claimAssessmentIdempotencyKey, setClaimAssessmentIdempotencyKey] = useState("");
  const [capabilityFamily, setCapabilityFamily] = useState<TIACapabilityFamily>("goods_supply_manufacture");
  const [capabilityActivity, setCapabilityActivity] = useState("");
  const [capabilityPreviews, setCapabilityPreviews] = useState<Record<string, TIACapabilityEvidenceProvenanceResponse>>({});
  const [capabilityPreviewLoading, setCapabilityPreviewLoading] = useState<string | null>(null);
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
      const [evidenceResult, verificationResult, assessmentResult] = await Promise.all([
        tiaCommercialApi.listEvidence(props.counterpartyId, props.businessId),
        tiaCommercialApi.listVerifications(props.counterpartyId, props.businessId),
        tiaCommercialApi.listClaimAssessments(props.counterpartyId, props.businessId),
      ]);
      setEvidence(evidenceResult.items);
      setVerifications(verificationResult.items);
      setClaimAssessments(assessmentResult.items);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load counterparty evidence and verification.");
    } finally { setLoading(false); }
  }

  async function refreshReceiptBindingHistory() {
    setReceiptBindingHistoryLoading(true);
    setReceiptBindingHistoryStatus("loading");
    try {
      const result = await tiaApi.d03ReceiptBindingHistory(
        props.requestId, props.counterpartyId, props.businessId,
      );
      setReceiptBindingHistory(result);
      setReceiptBindingHistoryStatus("available");
    } catch (reason) {
      setReceiptBindingHistory(null);
      const message = reason instanceof Error ? reason.message : "D03 receipt history is unavailable.";
      setReceiptBindingHistoryStatus(message.toLowerCase().includes("owner") ? "owner_required" : "unavailable");
    } finally { setReceiptBindingHistoryLoading(false); }
  }

  useEffect(() => {
    setCapabilityPreviews({});
    setCapabilityActivity("");
    setReceiptBindingHistory(null);
    void refreshRecords();
    void refreshReceiptBindingHistory();
  }, [props.counterpartyId, props.businessId, props.requestId]);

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

  async function assessSelectedClaim(event: FormEvent) {
    event.preventDefault();
    const selectedRecords = evidence.filter(item => selectedEvidence.includes(item.evidence_id));
    const claimKeys = [...new Set(selectedRecords.map(item => item.claim_key))];
    if (selectedRecords.length === 0 || claimKeys.length !== 1 || !claimAssessmentRationale.trim()) {
      setError("Select one or more evidence records for exactly one claim and provide the Owner assessment rationale.");
      return;
    }
    const idempotencyKey = claimAssessmentIdempotencyKey || newAssessmentKey();
    if (!claimAssessmentIdempotencyKey) setClaimAssessmentIdempotencyKey(idempotencyKey);
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaCommercialApi.assessClaim({
        scope: { group_id: props.groupId, company_id: props.companyId, business_id: props.businessId },
        subject_type: "counterparty", subject_id: props.counterpartyId,
        claim_key: claimKeys[0], classification: claimAssessmentClassification,
        evidence_ids: selectedRecords.map(record => record.evidence_id),
        rationale: claimAssessmentRationale.trim(),
      }, idempotencyKey);
      setClaimAssessments(current => [item, ...current.filter(existing => existing.assessment_id !== item.assessment_id)]);
      setClaimAssessmentRationale(""); setClaimAssessmentIdempotencyKey("");
      setNotice(`Owner claim assessment recorded: ${item.assessment_id} · ${item.classification}`);
    } catch (reason) {
      // Keep the same key after an ambiguous failure so a retry cannot create a second assessment.
      setError(reason instanceof Error ? reason.message : "Unable to record the Owner claim assessment.");
    } finally { setLoading(false); }
  }

  async function previewCapabilityProvenance(item: TIAEvidenceRecord) {
    if (!capabilityActivity.trim()) {
      setError("Enter the source-grounded capability activity before requesting a D03 provenance preview.");
      return;
    }
    setCapabilityPreviewLoading(item.evidence_id);
    setError(""); setNotice("");
    try {
      const result = await tiaApi.previewCapabilityEvidenceProvenance(
        props.requestId, props.businessId, {
          counterparty_id: props.counterpartyId,
          evidence_id: item.evidence_id,
          family: capabilityFamily,
          activity: capabilityActivity.trim(),
        },
      );
      setCapabilityPreviews(current => ({ ...current, [item.evidence_id]: result }));
      setNotice(result.has_exact_source_evidence
        ? "Exact D03 source provenance match found. This is not a claim verification."
        : "No exact D03 source provenance match was established. Review the returned gaps.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to preview D03 capability provenance.");
    } finally { setCapabilityPreviewLoading(null); }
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
        <div className="tia-intake-form">
          <label>Capability family<select value={capabilityFamily} onChange={event => setCapabilityFamily(event.target.value as TIACapabilityFamily)}>
            <option value="goods_supply_manufacture">Goods supply / manufacture</option>
            <option value="export_import_distribution">Export / import / distribution</option>
            <option value="transport_freight">Transport / freight</option>
            <option value="port_terminal_operations">Port / terminal operations</option>
            <option value="warehousing_handling">Warehousing / handling</option>
            <option value="inspection_testing">Inspection / testing</option>
          </select></label>
          <label>Source-grounded capability activity<input value={capabilityActivity} onChange={event => setCapabilityActivity(event.target.value)} maxLength={500} placeholder="e.g. exports crude fish oil" /></label>
          <p className="coverage-boundary">The preview uses one selected TIA evidence record and exact source-URL equality against the complete D03 evidence page. It creates no capability record and does not infer dimensions, geography, capacity or availability.</p>
        </div>
        {!evidence.length ? <div className="empty">No evidence records are available for this counterparty.</div> :
          <div className="tia-evidence-list">{evidence.map(item => {
            const preview = capabilityPreviews[item.evidence_id];
            return <div className="tia-evidence-item" key={item.evidence_id}>
              <label>
                <input type="checkbox" checked={selectedEvidence.includes(item.evidence_id)} onChange={event => { setClaimAssessmentIdempotencyKey(""); setSelectedEvidence(current => event.target.checked ? [...current, item.evidence_id] : current.filter(id => id !== item.evidence_id)); }} />
                <span><b>{item.claim_key}</b><small>{item.evidence_id} · {item.polarity} · {item.source_name}</small><small>{item.observation}</small></span>
              </label>
              <button className="text-button" type="button" disabled={capabilityPreviewLoading !== null || !capabilityActivity.trim()}
                onClick={() => void previewCapabilityProvenance(item)}>
                {capabilityPreviewLoading === item.evidence_id ? "Checking D03…" : "Preview D03 source match"}
              </button>
              {preview && <div className="coverage-boundary">
                <b>Provenance preview · {preview.link_status} · {preview.page_outcome ?? "no D03 page"}</b>
                <small>Claim: {preview.claim_key} · {preview.family} · {preview.activity}</small>
                <small>Assessment state: {preview.assessment_state.toUpperCase()} · Persisted: no</small>
                {preview.source_links.map(link => <div key={link.tia_evidence_id}>
                  <small>TIA evidence {link.tia_evidence_id}</small>
                  {link.d03_evidence.map(record => <small key={record.evidence_id + ":" + record.version}>
                    D03 {record.evidence_id} v{record.version} · {record.status.toUpperCase()} · {record.title} · {record.publisher}
                  </small>)}
                </div>)}
                {preview.gaps.map(gap => <small key={gap}>Gap: {gap}</small>)}
                {preview.warnings.map(warning => <small key={warning}>Boundary: {warning}</small>)}
                <small>Exact source linkage is provenance only; it does not verify the claim, supplier, current capability or stock.</small>
              </div>}
            </div>;
          })}</div>}
      </div>
      <div>
        <div className="section-heading"><div><h2>Owner claim assessment</h2><p>Record an attributable assessment over selected evidence for one exact claim.</p></div></div>
        <form className="tia-intake-form" onSubmit={assessSelectedClaim}>
          <label>Assessment classification<select value={claimAssessmentClassification} onChange={event => { setClaimAssessmentIdempotencyKey(""); setClaimAssessmentClassification(event.target.value as TIAClaimAssessmentRecord["classification"]); }}>
            <option value="unverified">Unverified</option><option value="confirmed">Confirmed</option><option value="corroborated">Corroborated</option><option value="conflicting">Conflicting</option><option value="outdated">Outdated</option><option value="rejected">Rejected</option>
          </select></label>
          <p className="tia-selection-note">Selected evidence: {selectedEvidence.length ? selectedEvidence.join(", ") : "None selected"}. {selectedRecordsClaimSummary(evidence, selectedEvidence)}</p>
          <label className="tia-full-field">Owner assessment rationale<textarea value={claimAssessmentRationale} onChange={event => { setClaimAssessmentIdempotencyKey(""); setClaimAssessmentRationale(event.target.value); }} required maxLength={5000} rows={3} /></label>
          <button className="refresh" type="submit" disabled={loading || !selectedEvidence.length || !claimAssessmentRationale.trim()}>Record Owner assessment</button>
          <p className="coverage-boundary">Owner-only action. This records an attributed assessment, not automatic verification, current stock, supplier-confirmed availability or a binding offer. Exact evidence references and assessment time are retained.</p>
        </form>
        <div className="section-heading"><div><h2>Claim assessment history</h2><p>{claimAssessments.length} recorded assessment(s).</p></div></div>
        {!claimAssessments.length ? <div className="empty">No claim assessments have been recorded for this counterparty.</div> :
          <div className="tia-evidence-list">{claimAssessments.map(item => <article className="tia-evidence-item" key={item.assessment_id}>
            <span><b>{item.claim_key} · {item.classification}</b><small>{item.assessment_id} · Evidence: {item.evidence_ids.join(", ")}</small><small>Owner employee: {item.assessed_by} · {item.assessed_at}</small><small>{item.rationale}</small></span>
          </article>)}</div>}
        <div className="section-heading">
          <div><h2>D03 byte-read receipt history</h2><p>Owner-only immutable receipt records for this exact TradeRequest and counterparty.</p></div>
          <button type="button" className="text-button" onClick={() => void refreshReceiptBindingHistory()} disabled={receiptBindingHistoryLoading}>
            {receiptBindingHistoryLoading ? "Refreshing…" : "Refresh receipt history"}
          </button>
        </div>
        <div className="coverage-boundary">D03 remains the evidence system of record. This view displays existing TIA-side typed byte-read receipts only; it does not re-read D03, open/download documents or change any binding.</div>
        {receiptBindingHistoryStatus === "loading" && <div className="empty">Loading Owner receipt history…</div>}
        {receiptBindingHistoryStatus === "owner_required" && <div className="empty">Owner-only: sign in with the project Owner account to review D03 byte-read receipts.</div>}
        {receiptBindingHistoryStatus === "unavailable" && <div className="empty">Receipt history is unavailable because the authorized TIA runtime/repository is not configured or the read failed.</div>}
        {receiptBindingHistoryStatus === "available" && receiptBindingHistory && <>
          <p className="tia-selection-note">{receiptBindingHistory.count} binding record(s) · current TradeRequest version {receiptBindingHistory.current_request_version} · {receiptBindingHistory.history_complete ? "complete bounded history" : "history is truncated or incomplete"}</p>
          {!receiptBindingHistory.items.length ? <div className="empty">No D03 byte-read receipt bindings are recorded for this request and counterparty.</div> :
            <div className="tia-evidence-list">{receiptBindingHistory.items.map(item => <article className="tia-evidence-item" key={item.binding_id}>
              <span>
                <b>{item.binding_id} · {item.request_link_status}</b>
                <small>TIA {item.tia_evidence_id} ↔ D03 {item.d03_evidence_id} v{item.d03_evidence_version} · D03 status {item.d03_evidence_status.toUpperCase()}</small>
                <small>Request {item.tia_request_id} v{item.tia_request_version} · link {item.tia_project_link_id} · D03 project {item.d03_project_id} v{item.d03_project_version ?? "unknown"}</small>
                <small>Source {item.d03_source_id} v{item.d03_source_record_version} ({item.d03_source_version_label}) · {item.source_url}</small>
                <small>Opaque document reference: {item.document_ref}</small>
                <small>Byte receipt: {item.size_bytes.toLocaleString()} bytes · SHA-256 {item.content_hash}</small>
                <small>Storage verifier: {item.storage_verifier_id} · verification: {item.verification_ref}</small>
                <small>Policy: {item.policy_verification_ref} · transfer: {item.transfer_authorization_ref}</small>
                <small>Purpose: {item.purpose} · destination: {item.destination_class}</small>
                <small>Verified at: {item.verified_at}</small>
                <small>D03 VERIFIED describes the D03 evidence state; it is not TIA claim verification or current supplier availability.</small>
              </span>
            </article>)}</div>}
          {!receiptBindingHistory.history_complete && <p className="coverage-boundary">The repository read reached its configured bound. Do not treat this list as complete history.</p>}
        </>}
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
