import { FormEvent, useEffect, useState } from "react";
import {
  tiaOfferAnalysisApi, TIAAnalysisRecord, TIAEvidenceRecord, TIAOfferRecord,
  TIARiskReviewRecord, TIAReportRecord, TIAEvidenceMappingRecord,
  TIAOfferFactEvidenceLinkInput,
} from "./api";

type Props = {
  requestId: string; counterpartyId: string; groupId: string;
  companyId: string | null; businessId: string; evidence: TIAEvidenceRecord[];
};

const split = (value: string) => value.split("\n").map(item => item.trim()).filter(Boolean);
const isoNow = () => new Date().toISOString().slice(0, 16);

export default function TIAOfferAnalysisWorkflow(props: Props) {
  const [offers, setOffers] = useState<TIAOfferRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [sourceReference, setSourceReference] = useState("");
  const [quotedAt, setQuotedAt] = useState(isoNow());
  const [price, setPrice] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [minimum, setMinimum] = useState("");
  const [maximum, setMaximum] = useState("");
  const [incoterm, setIncoterm] = useState("FOB");
  const [port, setPort] = useState("");
  const [evidenceId, setEvidenceId] = useState("");
  const [validUntil, setValidUntil] = useState("");
  const [paymentTerms, setPaymentTerms] = useState("");
  const [leadTime, setLeadTime] = useState("");
  const [qualityKey, setQualityKey] = useState("grade");
  const [qualityValue, setQualityValue] = useState("");
  const [qualityUnit, setQualityUnit] = useState("as quoted");
  const [openQuestions, setOpenQuestions] = useState("");
  const [selectedOfferId, setSelectedOfferId] = useState("");
  const [baseCurrency, setBaseCurrency] = useState("USD");
  const [offerFx, setOfferFx] = useState("1");
  const [freight, setFreight] = useState("");
  const [insurance, setInsurance] = useState("");
  const [customs, setCustoms] = useState("");
  const [sellingPrice, setSellingPrice] = useState("");
  const [sellingFx, setSellingFx] = useState("1");
  const [assumptions, setAssumptions] = useState("");
  const [excludedCosts, setExcludedCosts] = useState("Taxes and duties not explicitly quoted; inland logistics not provided");
  const [analysis, setAnalysis] = useState<TIAAnalysisRecord | null>(null);
  const [riskDisposition, setRiskDisposition] = useState<"proceed_to_next_review" | "hold_for_clarification" | "reject_offer">("hold_for_clarification");
  const [riskSeverity, setRiskSeverity] = useState<"low" | "medium" | "high" | "critical" | "unknown">("unknown");
  const [riskKey, setRiskKey] = useState("commercial_completeness");
  const [riskRationale, setRiskRationale] = useState("");
  const [mitigation, setMitigation] = useState("");
  const [riskReview, setRiskReview] = useState<TIARiskReviewRecord | null>(null);
  const [reportOpenItems, setReportOpenItems] = useState("");
  const [report, setReport] = useState<TIAReportRecord | null>(null);
  const [factLinks, setFactLinks] = useState<TIAEvidenceMappingRecord[]>([]);
  const [inputLinks, setInputLinks] = useState<TIAEvidenceMappingRecord[]>([]);
  const [mappingLoading, setMappingLoading] = useState(false);
  const [factKey, setFactKey] = useState("price");
  const [factSubkey, setFactSubkey] = useState("");
  const [factValueSnapshot, setFactValueSnapshot] = useState("");
  const [factEvidenceId, setFactEvidenceId] = useState("");
  const [factLocator, setFactLocator] = useState("");
  const [factExtractionMethod, setFactExtractionMethod] = useState("owner_reviewed_manual_mapping");
  const [factReviewed, setFactReviewed] = useState(false);
  const [inputKey, setInputKey] = useState("freight");
  const [inputKind, setInputKind] = useState("freight");
  const [inputValueSnapshot, setInputValueSnapshot] = useState("");
  const [inputEvidenceId, setInputEvidenceId] = useState("");
  const [inputLocator, setInputLocator] = useState("");
  const [inputExtractionMethod, setInputExtractionMethod] = useState("owner_reviewed_source_input_mapping");
  const [inputUnit, setInputUnit] = useState("per_tonne");
  const [inputCurrency, setInputCurrency] = useState("USD");
  const [inputBaseCurrency, setInputBaseCurrency] = useState("USD");
  const [inputReviewed, setInputReviewed] = useState(false);

  async function refreshOffers() {
    setLoading(true); setError("");
    try {
      const result = await tiaOfferAnalysisApi.listOffers(props.requestId, props.businessId);
      setOffers(result.items);
      if (!selectedOfferId && result.items.length) setSelectedOfferId(result.items[0].offer_id);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load offer records.");
    } finally { setLoading(false); }
  }
  async function refreshEvidenceMappings(offerId = selectedOfferId) {
    if (!offerId) { setFactLinks([]); setInputLinks([]); return; }
    setMappingLoading(true);
    try {
      const result = await tiaOfferAnalysisApi.listEvidenceMappings(
        offerId, props.requestId, props.businessId,
      );
      setFactLinks(result.fact_links);
      setInputLinks(result.input_links);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load evidence mappings.");
    } finally { setMappingLoading(false); }
  }

  useEffect(() => { void refreshOffers(); }, [props.requestId, props.businessId]);
  useEffect(() => { void refreshEvidenceMappings(selectedOfferId); }, [selectedOfferId, props.requestId, props.businessId]);
  useEffect(() => {
    if (!factEvidenceId && props.evidence.length) setFactEvidenceId(props.evidence[0].evidence_id);
    if (!inputEvidenceId && props.evidence.length) setInputEvidenceId(props.evidence[0].evidence_id);
  }, [props.evidence, factEvidenceId, inputEvidenceId]);

  async function receiveOffer(event: FormEvent) {
    event.preventDefault();
    if (!sourceReference.trim() || !price.trim() || !minimum.trim() || !maximum.trim() || !port.trim() || !evidenceId) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.receiveOffer({
        scope: { group_id: props.groupId, company_id: props.companyId, business_id: props.businessId },
        request_id: props.requestId, counterparty_id: props.counterpartyId,
        source_reference: sourceReference.trim(), quoted_at: new Date(quotedAt).toISOString(),
        price_per_tonne: price.trim(), currency, quantity_min_tonnes: minimum.trim(),
        quantity_max_tonnes: maximum.trim(), incoterm_code: incoterm, incoterm_version: "Incoterms 2020",
        delivery_port: port.trim(),
        quality_specs: qualityValue.trim() ? [{ key: qualityKey.trim(), value: qualityValue.trim(), unit: qualityUnit.trim() }] : [],
        source_evidence_ids: [evidenceId], original_price_text: `${price.trim()} ${currency} / tonne`,
        valid_until: validUntil ? new Date(validUntil).toISOString() : null,
        payment_terms: paymentTerms.trim(), lead_time_days: leadTime.trim() ? Number(leadTime) : null,
        open_questions: split(openQuestions),
      });
      setOffers(current => [item, ...current]); setSelectedOfferId(item.offer_id);
      setNotice(`Offer captured: ${item.offer_id}. Supplier origin and quotation authenticity remain unverified.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to capture offer.");
    } finally { setLoading(false); }
  }

  async function runAnalysis(event: FormEvent) {
    event.preventDefault();
    const offer = offers.find(item => item.offer_id === selectedOfferId);
    if (!offer || !baseCurrency.trim() || !offerFx.trim()) return;
    const costComponents = [
      { key: "freight", value: freight },
      { key: "insurance", value: insurance },
      { key: "customs_and_port", value: customs },
    ].filter(item => item.value.trim()).map(item => ({
      key: item.key, amount_per_tonne: item.value.trim(), currency: baseCurrency,
      fx_rate_to_base: "1",
    }));
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.analyze(props.requestId, props.businessId, {
        offer_id: offer.offer_id, base_currency: baseCurrency, offer_fx_rate_to_base: offerFx,
        required_component_keys: ["freight", "insurance", "customs_and_port"],
        cost_components: costComponents,
        selling_price_per_tonne: sellingPrice.trim() || null,
        selling_price_currency: sellingPrice.trim() ? baseCurrency : null,
        selling_price_fx_rate_to_base: sellingPrice.trim() ? sellingFx : null,
        assumptions: split(assumptions), excluded_costs: split(excludedCosts),
      });
      setAnalysis(item);
      setAnalysisLookupId(item.analysis_id);
      setSavedAnalysis(null);
      setReadError("");
      setNotice(`Commercial analysis recorded: ${item.analysis_id}. Use Open saved analysis to verify persisted details under the separate read permission.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record commercial analysis.");
    } finally { setLoading(false); }
  }

  async function recordFactEvidenceMapping(event: FormEvent) {
    event.preventDefault();
    const offer = offers.find(item => item.offer_id === selectedOfferId);
    if (!offer || !factValueSnapshot.trim() || !factEvidenceId || !factExtractionMethod.trim()) return;
    if (["quality_spec", "other"].includes(factKey) && !factSubkey.trim()) return;
    const evidence = props.evidence.find(item => item.evidence_id === factEvidenceId);
    if (!evidence) return;
    setMappingLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.recordOfferFactEvidenceLink(offer.offer_id, {
        request_id: props.requestId, business_id: props.businessId,
        offer_version: offer.version, fact_key: factKey as TIAOfferFactEvidenceLinkInput["fact_key"],
        fact_subkey: factSubkey.trim() || null,
        fact_value_snapshot: factValueSnapshot.trim(), evidence_id: factEvidenceId,
        source_locator: factLocator.trim() || evidence.source_url,
        extraction_method: factExtractionMethod.trim(),
        state: factReviewed ? "mapping_reviewed" : "unassessed",
      });
      setFactValueSnapshot(""); setFactSubkey(""); setFactReviewed(false);
      setNotice(`Offer fact mapping recorded: ${item.link_id}. Mapping review does not verify the claim or source authenticity.`);
      await refreshEvidenceMappings(offer.offer_id);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record Offer fact mapping.");
    } finally { setMappingLoading(false); }
  }

  async function recordInputEvidenceMapping(event: FormEvent) {
    event.preventDefault();
    const offer = offers.find(item => item.offer_id === selectedOfferId);
    if (!offer || !inputKey.trim() || !inputValueSnapshot.trim() || !inputEvidenceId || !inputExtractionMethod.trim()) return;
    const evidence = props.evidence.find(item => item.evidence_id === inputEvidenceId);
    if (!evidence) return;
    setMappingLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.recordAnalysisInputEvidenceLink(offer.offer_id, {
        request_id: props.requestId, business_id: props.businessId,
        offer_version: offer.version, input_key: inputKey.trim(),
        input_kind: inputKind, input_value_snapshot: inputValueSnapshot.trim(),
        evidence_id: inputEvidenceId, source_locator: inputLocator.trim() || evidence.source_url,
        extraction_method: inputExtractionMethod.trim(),
        unit: inputUnit.trim() || null, currency: inputCurrency.trim() || null,
        base_currency: inputBaseCurrency.trim() || null,
        state: inputReviewed ? "mapping_reviewed" : "unassessed",
      });
      setInputValueSnapshot(""); setInputReviewed(false);
      setNotice(`Calculation input mapping recorded: ${item.link_id}. It will be eligible for SOURCE_STATED analysis only when its exact snapshot matches.`);
      await refreshEvidenceMappings(offer.offer_id);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record calculation input mapping.");
    } finally { setMappingLoading(false); }
  }

  async function recordRisk(event: FormEvent) {
    event.preventDefault();
    if (!selectedOfferId || !evidenceId || !riskRationale.trim() || !riskKey.trim()) return;
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.recordRiskReview(selectedOfferId, props.businessId, {
        disposition: riskDisposition, rationale: riskRationale.trim(),
        flags: [{ risk_key: riskKey.trim(), severity: riskSeverity,
          rationale: riskRationale.trim(), evidence_ids: [evidenceId], mitigation: mitigation.trim() }],
      });
      setRiskReview(item);
      setNotice(`Manual risk review recorded: ${item.review_id}. This is not legal or regulatory clearance.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record risk review.");
    } finally { setLoading(false); }
  }

  async function generateReport(event: FormEvent) {
    event.preventDefault();
    setLoading(true); setError(""); setNotice("");
    try {
      const item = await tiaOfferAnalysisApi.generateReport(props.requestId, props.businessId, split(reportOpenItems));
      setReport(item);
      setNotice(`Persisted report generated: ${item.report_id}.`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to generate report.");
    } finally { setLoading(false); }
  }

  const selectedOffer = offers.find(item => item.offer_id === selectedOfferId);
  const result = analysis?.results.find(item => item.offer_id === selectedOfferId);
  const [analysisLookupId, setAnalysisLookupId] = useState("");
  const [savedAnalysis, setSavedAnalysis] = useState<TIAAnalysisRecord | null>(null);
  const [readLoading, setReadLoading] = useState(false);
  const [readError, setReadError] = useState("");

  async function openSavedAnalysis(event?: FormEvent) {
    event?.preventDefault();
    const id = analysisLookupId.trim();
    if (!id) return;
    setReadLoading(true); setReadError(""); setSavedAnalysis(null);
    try {
      const record = await tiaOfferAnalysisApi.readAnalysis(id, props.businessId);
      if (record.scope.business_id !== props.businessId || record.request_id !== props.requestId) {
        throw new Error("The returned analysis does not match the currently selected request and Business scope.");
      }
      setSavedAnalysis(record);
      setNotice(`Saved analysis opened: ${record.analysis_id}.`);
    } catch (reason) {
      setReadError(reason instanceof Error ? reason.message : "Unable to read the saved commercial analysis.");
    } finally { setReadLoading(false); }
  }

  return <section className="tia-offer-workflow">
    <div className="section-heading"><div><h2>Offer intake & commercial evaluation</h2><p>Structured manual capture, explicit assumptions and evidence-linked review.</p></div><button className="text-button" onClick={() => void refreshOffers()} disabled={loading}>Refresh offers</button></div>
    <div className="coverage-boundary">Only capture quotations received through an independently controlled channel. A source reference and evidence link do not authenticate the supplier or quotation. FX rates and cost inputs below are manually supplied assumptions, not live market data.</div>
    {error && <div className="error" role="alert"><b>Offer workflow unavailable</b><span>{error}</span></div>}
    {notice && <div className="tia-success" role="status">{notice}</div>}
    <div className="tia-commercial-grid">
      <div>
        <div className="section-heading"><div><h2>Capture supplier offer</h2><p>Link the offer to at least one existing evidence record.</p></div></div>
        <form className="tia-intake-form" onSubmit={receiveOffer}>
          <label>Source reference<input value={sourceReference} onChange={event => setSourceReference(event.target.value)} required maxLength={2048} placeholder="Controlled email/document reference" /></label>
          <label>Quotation date/time<input type="datetime-local" value={quotedAt} onChange={event => setQuotedAt(event.target.value)} required /></label>
          <label>Price per tonne<input type="number" min="0.000001" step="any" value={price} onChange={event => setPrice(event.target.value)} required /></label>
          <label>Currency<input value={currency} onChange={event => setCurrency(event.target.value.toUpperCase())} required maxLength={3} minLength={3} /></label>
          <label>Minimum quantity (tonnes)<input type="number" min="0.000001" step="any" value={minimum} onChange={event => setMinimum(event.target.value)} required /></label>
          <label>Maximum quantity (tonnes)<input type="number" min="0.000001" step="any" value={maximum} onChange={event => setMaximum(event.target.value)} required /></label>
          <label>Incoterm<input value={incoterm} onChange={event => setIncoterm(event.target.value.toUpperCase())} required maxLength={20} /></label>
          <label>Delivery port<input value={port} onChange={event => setPort(event.target.value)} required maxLength={200} /></label>
          <label>Evidence reference<select value={evidenceId} onChange={event => setEvidenceId(event.target.value)} required><option value="">Select evidence…</option>{props.evidence.map(item => <option key={item.evidence_id} value={item.evidence_id}>{item.evidence_id} · {item.claim_key}</option>)}</select></label>
          <label>Offer valid until<input type="datetime-local" value={validUntil} onChange={event => setValidUntil(event.target.value)} /></label>
          <label>Payment terms<input value={paymentTerms} onChange={event => setPaymentTerms(event.target.value)} maxLength={1000} /></label>
          <label>Lead time (days)<input type="number" min="0" max="3650" value={leadTime} onChange={event => setLeadTime(event.target.value)} /></label>
          <label>Quality spec key<input value={qualityKey} onChange={event => setQualityKey(event.target.value)} maxLength={128} /></label>
          <label>Quality spec value<input value={qualityValue} onChange={event => setQualityValue(event.target.value)} maxLength={300} /></label>
          <label>Quality spec unit<input value={qualityUnit} onChange={event => setQualityUnit(event.target.value)} maxLength={80} /></label>
          <label className="tia-full-field">Open questions (one per line)<textarea value={openQuestions} onChange={event => setOpenQuestions(event.target.value)} rows={3} /></label>
          <button className="refresh" type="submit" disabled={loading || !evidenceId || !sourceReference.trim() || !price.trim() || !minimum.trim() || !maximum.trim() || !port.trim()}>Capture offer</button>
        </form>
      </div>
      <div>
        <div className="section-heading"><div><h2>Offers in this request</h2><p>{offers.length} record(s).</p></div></div>
        {!offers.length ? <div className="empty">No offers have been captured for this request.</div> :
          <div className="tia-evidence-list">{offers.map(item => <label className="tia-evidence-item" key={item.offer_id}>
            <input type="radio" name="tia-selected-offer" checked={selectedOfferId === item.offer_id} onChange={() => { setSelectedOfferId(item.offer_id); setAnalysis(null); setRiskReview(null); }} />
            <span><b>{item.offer_id} · {item.price_per_tonne} {item.currency}/tonne</b><small>{item.counterparty_id} · {item.incoterm_code} · {item.delivery_port} · {item.status}</small><small>Validity: {item.valid_until || "Not supplied"} · Evidence: {item.source_evidence_ids.join(", ")}</small></span>
          </label>)}</div>}
        {selectedOffer && <div className="tia-selection-note">Selected offer: {selectedOffer.offer_id}. Quantity range {selectedOffer.quantity_min_tonnes}–{selectedOffer.quantity_max_tonnes} tonnes. Original source: {selectedOffer.source_reference}</div>}
      </div>
    </div>

    <div className="tia-detail">
      <div className="section-heading"><div><h2>Evidence mapping for selected offer</h2><p>Bind exact field/input snapshots to existing evidence records before using SOURCE_STATED provenance.</p></div><button type="button" className="text-button" onClick={() => void refreshEvidenceMappings()} disabled={mappingLoading || !selectedOffer}>Refresh mappings</button></div>
      <div className="coverage-boundary">A reviewed mapping records that you matched a field to an evidence item. It does not authenticate the source, prove the claim, or verify the original file bytes. Use the exact value and current Offer version.</div>
      {!selectedOffer ? <div className="empty">Select an Offer to manage its evidence mappings.</div> : <>
        <div className="tia-rfq-state"><div><b>{selectedOffer.offer_id} · version {selectedOffer.version}</b><small>{factLinks.length} Offer fact mapping(s) · {inputLinks.length} calculation-input mapping(s) · {mappingLoading ? "Refreshing…" : "Current version only"}</small></div></div>
        <div className="tia-commercial-grid">
          <div>
            <h3>Map an Offer fact</h3>
            <form className="tia-intake-form" onSubmit={recordFactEvidenceMapping}>
              <label>Offer fact<select value={factKey} onChange={event => setFactKey(event.target.value)}><option value="price">Price</option><option value="currency">Currency</option><option value="quantity_min">Minimum quantity</option><option value="quantity_max">Maximum quantity</option><option value="incoterm">Incoterm</option><option value="delivery_port">Delivery port</option><option value="quoted_at">Quoted at</option><option value="valid_until">Valid until</option><option value="payment_terms">Payment terms</option><option value="lead_time">Lead time</option><option value="quality_spec">Quality specification</option><option value="other">Other</option></select></label>
              {["quality_spec", "other"].includes(factKey) && <label>Fact subkey<input value={factSubkey} onChange={event => setFactSubkey(event.target.value)} required maxLength={128} /></label>}
              <label>Exact Offer value snapshot<input value={factValueSnapshot} onChange={event => setFactValueSnapshot(event.target.value)} required maxLength={2048} placeholder="Must exactly match the saved Offer field" /></label>
              <label>Evidence item<select value={factEvidenceId} onChange={event => setFactEvidenceId(event.target.value)} required><option value="">Select evidence…</option>{props.evidence.map(item => <option key={item.evidence_id} value={item.evidence_id}>{item.evidence_id} · {item.claim_key}</option>)}</select></label>
              <label>Source locator<input value={factLocator} onChange={event => setFactLocator(event.target.value)} maxLength={2048} placeholder="URL fragment, page/section or field locator" /></label>
              <label>Extraction / review method<input value={factExtractionMethod} onChange={event => setFactExtractionMethod(event.target.value)} required maxLength={128} /></label>
              <label className="tia-full-field"><input type="checkbox" checked={factReviewed} onChange={event => setFactReviewed(event.target.checked)} /> I reviewed this field-to-evidence association (not source authenticity or claim truth).</label>
              <button className="refresh" type="submit" disabled={mappingLoading || !selectedOffer || !factValueSnapshot.trim() || !factEvidenceId}>Save Offer fact mapping</button>
            </form>
          </div>
          <div>
            <h3>Map a calculation input</h3>
            <form className="tia-intake-form" onSubmit={recordInputEvidenceMapping}>
              <label>Input key<input value={inputKey} onChange={event => setInputKey(event.target.value)} required maxLength={128} placeholder="freight, insurance, offer_fx_rate_to_base…" /></label>
              <label>Input kind<select value={inputKind} onChange={event => setInputKind(event.target.value)}><option value="freight">Freight</option><option value="insurance">Insurance</option><option value="port_charges">Port charges</option><option value="customs_duty">Customs duty</option><option value="tax">Tax</option><option value="inland_transport">Inland transport</option><option value="handling">Handling</option><option value="fx_rate">FX rate</option><option value="cost_component">Other cost component</option><option value="other">Other</option></select></label>
              <label>Exact input value snapshot<input value={inputValueSnapshot} onChange={event => setInputValueSnapshot(event.target.value)} required maxLength={2048} placeholder="Exact numeric/text value used in provenance" /></label>
              <label>Evidence item<select value={inputEvidenceId} onChange={event => setInputEvidenceId(event.target.value)} required><option value="">Select evidence…</option>{props.evidence.map(item => <option key={item.evidence_id} value={item.evidence_id}>{item.evidence_id} · {item.claim_key}</option>)}</select></label>
              <label>Source locator<input value={inputLocator} onChange={event => setInputLocator(event.target.value)} maxLength={2048} placeholder="URL fragment, page/section or field locator" /></label>
              <label>Extraction / review method<input value={inputExtractionMethod} onChange={event => setInputExtractionMethod(event.target.value)} required maxLength={128} /></label>
              <label>Unit<input value={inputUnit} onChange={event => setInputUnit(event.target.value)} maxLength={64} /></label>
              <label>Source currency<input value={inputCurrency} onChange={event => setInputCurrency(event.target.value.toUpperCase())} maxLength={3} /></label>
              <label>Base currency<input value={inputBaseCurrency} onChange={event => setInputBaseCurrency(event.target.value.toUpperCase())} maxLength={3} /></label>
              <label className="tia-full-field"><input type="checkbox" checked={inputReviewed} onChange={event => setInputReviewed(event.target.checked)} /> I reviewed this input-to-evidence association (not source authenticity or claim truth).</label>
              <button className="refresh" type="submit" disabled={mappingLoading || !selectedOffer || !inputKey.trim() || !inputValueSnapshot.trim() || !inputEvidenceId}>Save calculation input mapping</button>
            </form>
          </div>
        </div>
        <h3>Persisted mappings · Offer version {selectedOffer.version}</h3>
        {!factLinks.length && !inputLinks.length ? <div className="empty">No evidence mappings recorded for this Offer version.</div> :
          <div className="tia-evidence-list">
            {factLinks.map(item => <article className="tia-evidence-item" key={item.link_id}><span><b>Offer fact · {item.fact_key}{item.fact_subkey ? `/${item.fact_subkey}` : ""} = {item.fact_value_snapshot}</b><small>{item.link_id} · Evidence {item.evidence_id} · {item.state}</small><small>Locator: {item.source_locator} · Linked by {item.linked_by} · {item.linked_at}</small><small>Mapping reviewed by: {item.mapping_reviewed_by || "Not reviewed"} · {item.mapping_reviewed_at || "No review time"}</small></span></article>)}
            {inputLinks.map(item => <article className="tia-evidence-item" key={item.link_id}><span><b>Input · {item.input_key} = {item.input_value_snapshot} {item.unit || ""}</b><small>{item.link_id} · {item.input_kind} · Evidence {item.evidence_id} · {item.state}</small><small>Currency: {item.currency || "Not supplied"} → {item.base_currency || "Not supplied"} · Locator: {item.source_locator}</small><small>Mapping reviewed by: {item.mapping_reviewed_by || "Not reviewed"} · {item.mapping_reviewed_at || "No review time"}</small></span></article>)}
          </div>}
      </>}
    </div>

    <div className="tia-detail">
      <div className="section-heading"><div><h2>Landed-cost & margin scenario</h2><p>One offer per scenario in this initial workspace. Enter every conversion and cost assumption explicitly.</p></div></div>
      <form className="tia-intake-form" onSubmit={runAnalysis}>
        <label>Offer<select value={selectedOfferId} onChange={event => { setSelectedOfferId(event.target.value); setAnalysis(null); setRiskReview(null); }} required><option value="">Select offer…</option>{offers.map(item => <option key={item.offer_id} value={item.offer_id}>{item.offer_id} · {item.price_per_tonne} {item.currency}</option>)}</select></label>
        <label>Base currency<input value={baseCurrency} onChange={event => setBaseCurrency(event.target.value.toUpperCase())} required maxLength={3} minLength={3} /></label>
        <label>Offer FX to base<input type="number" min="0.00000001" step="any" value={offerFx} onChange={event => setOfferFx(event.target.value)} required /></label>
        <label>Freight / tonne<input type="number" min="0" step="any" value={freight} onChange={event => setFreight(event.target.value)} placeholder="Leave blank if unknown" /></label>
        <label>Insurance / tonne<input type="number" min="0" step="any" value={insurance} onChange={event => setInsurance(event.target.value)} placeholder="Leave blank if unknown" /></label>
        <label>Customs & port / tonne<input type="number" min="0" step="any" value={customs} onChange={event => setCustoms(event.target.value)} placeholder="Leave blank if unknown" /></label>
        <label>Selling price / tonne<input type="number" min="0.000001" step="any" value={sellingPrice} onChange={event => setSellingPrice(event.target.value)} placeholder="Optional" /></label>
        <label>Selling FX to base<input type="number" min="0.00000001" step="any" value={sellingFx} onChange={event => setSellingFx(event.target.value)} /></label>
        <label className="tia-full-field">Assumptions (one per line)<textarea value={assumptions} onChange={event => setAssumptions(event.target.value)} rows={2} /></label>
        <label className="tia-full-field">Excluded / unpriced costs (one per line)<textarea value={excludedCosts} onChange={event => setExcludedCosts(event.target.value)} rows={2} /></label>
        <button className="refresh" type="submit" disabled={loading || !selectedOffer || !baseCurrency.trim() || !offerFx.trim()}>Record analysis</button>
      </form>
      {result && <div className="tia-rfq-state"><div><b>Analysis {analysis?.analysis_id} · {result.status}</b><small>Base offer: {result.base_price_per_tonne} {result.base_currency}/tonne · Additional costs: {result.additional_costs_per_tonne}</small><small>Landed cost: {result.total_landed_cost_per_tonne ?? "INCOMPLETE"} · Gross margin: {result.gross_margin_per_tonne ?? "Not calculated"} {result.gross_margin_percent ? `(${result.gross_margin_percent}%)` : ""}</small><small>Missing inputs: {result.missing_components.join(", ") || "None"} · Excluded: {result.excluded_costs.join("; ")}</small></div></div>}
    </div>

    <div className="tia-detail tia-analysis-detail">
      <div className="section-heading"><div><h2>Saved analysis & input provenance</h2><p>Open a persisted analysis by ID. Foundation enforces the distinct analysis-read permission and exact Business scope.</p></div></div>
      <form className="tia-intake-form" onSubmit={openSavedAnalysis}>
        <label>Analysis ID<input value={analysisLookupId} onChange={event => { setAnalysisLookupId(event.target.value); setSavedAnalysis(null); setReadError(""); }} required maxLength={128} placeholder="ANL-…" /></label>
        <button className="refresh" type="submit" disabled={readLoading || !analysisLookupId.trim()}>{readLoading ? "Opening…" : "Open saved analysis"}</button>
      </form>
      {readError && <div className="error" role="alert"><b>Saved analysis unavailable</b><span>{readError}</span></div>}
      {savedAnalysis && <div className="tia-analysis-saved" aria-live="polite">
        <div className="tia-rfq-state"><div>
          <b>{savedAnalysis.analysis_id} · {savedAnalysis.request_id}</b>
          <small>Business: {savedAnalysis.scope.business_id} · Analyst: {savedAnalysis.analyst_id}</small>
          <small>Analyzed: {new Date(savedAnalysis.analyzed_at).toLocaleString()} · Base currency: {savedAnalysis.base_currency}</small>
          <small>Ranking: {savedAnalysis.ranking_complete ? "Complete" : "Incomplete"} · Ranked offers: {savedAnalysis.ranked_offer_ids.join(", ") || "None"}</small>
        </div></div>
        <h3>Persisted scenario snapshots</h3>
        {!savedAnalysis.scenario_snapshots.length ? <div className="empty">No scenario snapshots were returned.</div> :
          savedAnalysis.scenario_snapshots.map(snapshot => <article className="tia-evidence-item" key={snapshot.offer_id}>
            <span><b>{snapshot.offer_id} · {snapshot.offer_price_per_tonne} {snapshot.offer_currency}/tonne</b>
              <small>Offer FX to {savedAnalysis.base_currency}: {snapshot.offer_fx_rate_to_base}</small>
              <small>Required components: {snapshot.required_component_keys.join(", ") || "None specified"}</small>
              <small>Cost inputs: {snapshot.cost_components.map(item => `${item.key}: ${item.amount_per_tonne} ${item.currency} (FX ${item.fx_rate_to_base})`).join("; ") || "None recorded"}</small>
              <small>Selling price: {snapshot.selling_price_per_tonne ?? "Not supplied"} {snapshot.selling_price_currency ?? ""}</small>
              <small>Offer evidence references: {snapshot.offer_source_evidence_ids.join(", ") || "None recorded"}</small>
              <small>Assumptions: {snapshot.assumptions.join("; ") || "None recorded"} · Excluded: {snapshot.excluded_costs.join("; ") || "None recorded"}</small>
            </span>
          </article>)}
        <h3>Input provenance</h3>
        {!savedAnalysis.input_provenance.length ? <div className="empty">No input provenance records were returned for this analysis.</div> :
          <div className="tia-evidence-list">{savedAnalysis.input_provenance.map(item => <article className="tia-evidence-item" key={item.provenance_id}>
            <span><b>{item.input_key} · {item.value_state.replaceAll("_", " ")}</b>
              <small>{item.provenance_id} · {item.input_kind} · Offer {item.offer_id}</small>
              <small>Value: {item.value_text ?? (item.value_state === "unknown" ? "UNKNOWN — no value recorded" : item.value_state === "not_applicable" ? "NOT APPLICABLE — no value recorded" : "No value recorded")}{item.unit ? ` ${item.unit}` : ""}{item.currency ? ` · ${item.currency}` : ""}{item.base_currency ? ` → ${item.base_currency}` : ""}</small>
              <small>Source reference: {item.source_reference || "None recorded"} · Evidence IDs: {item.source_evidence_ids.join(", ") || "None"}</small>
              <small>Persisted mapping refs: {(item.source_mapping_refs ?? []).join(", ") || "None / not mapped"}</small>
              <small>Observed: {item.source_observed_at || "Not supplied"} · Collected: {item.collected_at || "Not supplied"} · Valid until: {item.valid_until || "Not supplied"}</small>
              <small>Assumption rationale: {item.assumption_rationale || "Not applicable / not supplied"} · Recorded by: {item.recorded_by} · {new Date(item.recorded_at).toLocaleString()}</small>
              <small>Mapping refs identify persisted field-to-evidence associations; they do not independently verify source authenticity or evidence-byte integrity.</small>
            </span>
          </article>)}</div>}
        <h3>Persisted calculated results</h3>
        <div className="tia-evidence-list">{savedAnalysis.results.map(item => <article className="tia-evidence-item" key={item.offer_id}>
          <span><b>{item.offer_id} · {item.status}</b>
            <small>Landed cost: {item.total_landed_cost_per_tonne ?? "INCOMPLETE"} {item.base_currency}/tonne · Margin: {item.gross_margin_per_tonne ?? "Not calculated"}</small>
            <small>Missing components: {item.missing_components.join(", ") || "None"} · Assumptions: {item.assumptions.join("; ") || "None"}</small>
          </span>
        </article>)}</div>
      </div>}
    </div>

    <div className="tia-detail">
      <div className="section-heading"><div><h2>Manual offer risk review</h2><p>Reviewer-entered risk, linked to selected source evidence; no automatic compliance verdict.</p></div></div>
      <form className="tia-intake-form" onSubmit={recordRisk}>
        <label>Offer<select value={selectedOfferId} onChange={event => { setSelectedOfferId(event.target.value); setAnalysis(null); setRiskReview(null); }} required><option value="">Select offer…</option>{offers.map(item => <option key={item.offer_id} value={item.offer_id}>{item.offer_id}</option>)}</select></label>
        <label>Disposition<select value={riskDisposition} onChange={event => setRiskDisposition(event.target.value as typeof riskDisposition)}><option value="proceed_to_next_review">Proceed to next review</option><option value="hold_for_clarification">Hold for clarification</option><option value="reject_offer">Reject offer</option></select></label>
        <label>Risk key<input value={riskKey} onChange={event => setRiskKey(event.target.value)} required maxLength={128} /></label>
        <label>Severity<select value={riskSeverity} onChange={event => setRiskSeverity(event.target.value as typeof riskSeverity)}><option value="unknown">Unknown</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></label>
        <label>Evidence reference<select value={evidenceId} onChange={event => setEvidenceId(event.target.value)} required><option value="">Select evidence…</option>{props.evidence.map(item => <option key={item.evidence_id} value={item.evidence_id}>{item.evidence_id} · {item.claim_key}</option>)}</select></label>
        <label className="tia-full-field">Rationale<textarea value={riskRationale} onChange={event => setRiskRationale(event.target.value)} required rows={3} maxLength={10000} /></label>
        <label className="tia-full-field">Mitigation / follow-up<textarea value={mitigation} onChange={event => setMitigation(event.target.value)} rows={2} maxLength={3000} /></label>
        <button className="refresh" type="submit" disabled={loading || !selectedOffer || !evidenceId || !riskRationale.trim()}>Record risk review</button>
      </form>
      {riskReview && <div className="tia-rfq-state"><div><b>Risk review {riskReview.review_id}</b><small>{riskReview.disposition} · {riskReview.flags.map(flag => `${flag.risk_key}: ${flag.severity}`).join("; ")}</small></div></div>}
    </div>

    <div className="tia-detail">
      <div className="section-heading"><div><h2>Generate commercial report</h2><p>Persist the report with linked records, open items and limitations.</p></div></div>
      <form className="tia-intake-form" onSubmit={generateReport}>
        <label className="tia-full-field">Additional open items (one per line)<textarea value={reportOpenItems} onChange={event => setReportOpenItems(event.target.value)} rows={3} placeholder="Outstanding specification, independent supplier confirmation…" /></label>
        <button className="refresh" type="submit" disabled={loading}>Generate persisted report</button>
      </form>
      {report && <div className="tia-report">
        <div className="section-heading"><div><h3>{report.title}</h3><p>{report.report_id} · {new Date(report.generated_at).toLocaleString()}</p></div></div>
        <div className="tia-report-links">Offers: {report.offer_ids.join(", ") || "None"} · Analyses: {report.analysis_ids.join(", ") || "None"} · Risk reviews: {report.risk_review_ids.join(", ") || "None"}</div>
        <h4>Open items</h4><ul>{report.open_items.map((item, index) => <li key={index}>{item}</li>)}</ul>
        <h4>Limitations</h4><ul>{report.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
        <details><summary>Full report</summary><pre>{report.markdown}</pre></details>
      </div>}
    </div>
  </section>;
}
