export type Candidate = {
  candidate_id: string; provider_id: string; model_id: string; tier: string;
  status: string; context_window_tokens: number | null;
  input_price_per_million: string | null; output_price_per_million: string | null;
  capabilities: string[]; rate_limit_notes: string | null; privacy_notes: string | null;
  region_notes: string | null; strengths: string[]; limitations: string[];
  sources: { url: string; label: string; checked_at: string }[];
  last_verified_at: string | null; version: number; recorded_at: string;
};
export type Evaluation = {
  evaluation_id: string; provider_id: string; model_id: string; dataset_version: string;
  started_at: string; completed_at: string; pass_rate: string;
  mean_factual_accuracy: string; mean_evidence_discipline: string;
  mean_language_quality: string; p95_latency_ms: number; total_estimated_cost: string;
  results: { case_id: string; accepted: boolean; failed_checks: string[];
    latency_ms: number; input_tokens: number; output_tokens: number; estimated_cost: string }[];
};
export type ModelRecommendation = {
  provider_id: string; model_id: string; candidate_id: string; evaluation_id: string;
  dataset_version: string; case_count: number; quality_score: string;
  p95_latency_ms: number; cost_per_case: string; composite_score: string | null;
  eligible: boolean; reasons: string[];
};
export type RecommendationReport = {
  dataset_version: string; generated_for: string;
  recommendation: ModelRecommendation | null; comparisons: ModelRecommendation[];
  confidence: "high" | "medium" | "low"; limitations: string[];
};
export type TIAResearchCoverageAssertion = {
  assertion_id: string; assertion_version: number; dimension: string;
  coverage_disposition: string; claim_label: string; evidence_refs: string[];
  freshness_state: string; status: string; canonical_ref: string | null;
  taxonomy_id: string | null; taxonomy_version: string | null;
  coverage_period_start: string | null; coverage_period_end: string | null;
  limitations: string;
};
export type TIAResearchDeskPlanResponse = {
  request_id: string; request_version: number; disposition: string;
  disposition_reason: string | null; query_count: number; source_target_count: number;
  coverage_denominator: number; uncovered_cells: string[];
  adaptive_country_map: { selected_count: number; exploratory_count: number; deferred_count: number;
    candidates: { country_code: string; country_name: string; role: string; disposition: string; disposition_reason: string }[];
  } | null;
  query_handoff: { query_plan: { content_digest: string; queries: { query_id: string; query_text: string; language: string;
    country_code: string | null; country_name: string | null; country_role: string | null; source_category: string }[] } } | null;
  exploratory_plan: { content_digest: string; query_count: number; queries: { query_id: string; query_text: string;
    language: string; country_text: string | null; source_category: string;
    disposition: string; reason_codes: string[] }[] } | null;
};
export type TIAResearchDeskDisclosureResponse = {
  request_id: string; request_version: number; plan_digest: string; payload_sha256: string;
  task_id: string; provider_id: string; provider_version: string; service_id: string;
  approval_request_id: string; evidence_ref: string; approval_status: string;
  expires_at: string; idempotent_replay: boolean;
  additional_provider_preparations?: { provider_id: string; provider_version: string;
    approval_request_id: string; approval_status: string; evidence_ref: string }[];
  queries: { query_id: string; query_text: string; language: string; country_code: string | null;
    country_role: string | null; country_text: string | null; source_category: string; reason_codes: string[] }[];
};
export type TIAResearchDeskRunResponse = {
  run_id: string | null; coverage_persistence_status: string; prior_run_id: string | null;
  execution: null | { search_result: { provider_id: string; provider_version: string;
    completed_query_ids: string[]; incomplete_query_ids: string[]; not_started_query_ids: string[];
    leads: { lead_id: string; query_id: string; title: string; url: string }[];
  }; usage_status: string | null };
  fallback_used: boolean; fallback_reason: string | null;
};

export type TIAResearchRunCoverageItem = {
  run_id: string; request_version: number; plan_digest: string; payload_digest: string;
  run_status: string; created_at: string; prior_run_id: string | null;
  planned_query_ids: string[]; attempted_query_ids: string[]; completed_query_ids: string[];
  incomplete_query_ids: string[]; not_started_query_ids: string[]; retryable_query_ids: string[];
  eligible_retry_query_ids: string[];
  provider_attempts: {
    provider_id: string; provider_version: string; service_id: string;
    attempted_query_ids: string[]; completed_query_ids: string[];
    incomplete_query_ids: string[]; not_started_query_ids: string[]; retryable_query_ids: string[];
  }[];
};
export type TIAResearchRunCoverageList = {
  request_id: string; count: number; items: TIAResearchRunCoverageItem[];
};

export type TIAResearchAttemptEvent = {
  event_id: string; run_id: string; prior_run_id: string | null; request_version: number;
  plan_digest: string; payload_digest: string; event_type: "STARTED" | "FINALIZED" | "UNKNOWN";
  provider_id: string; provider_version: string; service_id: string;
  planned_query_ids: string[]; occurred_at: string; reason_code: string | null;
};
export type TIAResearchAttemptEventList = {
  request_id: string; count: number; truncated: boolean; items: TIAResearchAttemptEvent[];
};

export type TIAD03ProjectLinkResponse = {
  link_id: string; request_id: string; request_version: number;
  project_id: string; project_version: number; created_by: string;
  created_at: string; created: boolean;
};
export type TIAD03ProjectEvidenceResponse = {
  request_id: string; request_version: number;
  link_status: string; link_id: string | null;
  project_id: string | null; project_version: number | null;
  page_outcome: string | null; read_complete: boolean;
  terminal_page: boolean | null; next_cursor: string | null;
  count: number;
  items: {
    evidence_id: string; version: number; status: string; source_id: string;
    source_url: string | null; publisher: string; title: string;
    published_at: string; retrieved_at: string;
    verified_by: string | null; verified_at: string | null;
  }[];
};

export type TIACapabilityFamily =
  | "goods_supply_manufacture"
  | "export_import_distribution"
  | "transport_freight"
  | "port_terminal_operations"
  | "warehousing_handling"
  | "inspection_testing";
export type TIAD03ReceiptBindingHistoryResponse = {
  request_id: string; counterparty_id: string; current_request_version: number;
  history_complete: boolean; truncated: boolean; count: number;
  items: {
    binding_id: string; request_link_status: "CURRENT" | "HISTORICAL" | "LINK_MISSING" | "LINK_CONFLICT" | "LEGACY_UNBOUND";
    tia_evidence_id: string; d03_evidence_id: string; d03_evidence_version: number;
    d03_evidence_status: string; d03_project_id: string; d03_project_version: number | null;
    d03_source_id: string; d03_source_record_version: number; d03_source_version_label: string;
    source_url: string; document_ref: string; content_hash: string; size_bytes: number;
    storage_verifier_id: string; verification_ref: string; policy_verification_ref: string;
    transfer_authorization_ref: string; purpose: string; destination_class: string;
    verified_at: string; tia_request_id: string | null; tia_request_version: number | null;
    tia_project_link_id: string | null;
  }[];
};
export type TIACapabilityEvidenceProvenanceResponse = {
  request_id: string; request_version: number; link_status: string;
  page_outcome: string | null; assertion_id: string; counterparty_id: string;
  claim_key: string; family: TIACapabilityFamily; activity: string;
  assessment_state: "unassessed"; persisted: false;
  has_exact_source_evidence: boolean;
  source_links: {
    tia_evidence_id: string;
    d03_evidence: {
      evidence_id: string; version: number; status: string; source_id: string;
      publisher: string; title: string; published_at: string; retrieved_at: string;
      verified_by: string | null; verified_at: string | null;
    }[];
  }[];
  gaps: string[]; warnings: string[];
};
export type TIACapabilityEvidenceProvenanceInput = {
  counterparty_id: string; evidence_id: string;
  family: TIACapabilityFamily; activity: string;
};

export type TIAResearchCoverageResponse = {
  request_id: string; request_version: number;
  scope: { group_id: string; company_id: string; business_id: string };
  outcome: string; read_complete: boolean; is_blocked: boolean;
  blocking_gaps: string[]; gap_codes: string[]; selected_source_ids: string[];
  requirements: {
    geography_role: string; country: string; product: string;
    coverage_state: string; source_ids: string[];
  }[];
  source_coverage: {
    source_id: string; source_version: number; trust_tier: string;
    permitted_use: string; assertions: TIAResearchCoverageAssertion[];
  }[];
};

export type TIAProductRequirementsStage =
  | "initial_discovery"
  | "product_matching"
  | "commercial_qualification"
  | "operational_analysis";

export type TIAProductRequirementsAssessment = {
  request_id: string;
  request_version: number;
  product_family: string;
  stage: TIAProductRequirementsStage;
  is_ready_for_stage: boolean;
  missing_fields: string[];
  clarification_questions: string[];
};

async function get<T>(path: string, statusMessages: Partial<Record<number, string>> = {}): Promise<T> {
  const response = await fetch(path, {
    method: "GET", credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    if (statusMessages[response.status]) throw new Error(statusMessages[response.status]);
    if (response.status === 401) throw new Error("Sign in with the authorized Owner account to view this page.");
    if (response.status === 403) throw new Error("Owner permission is required for model management.");
    if (response.status === 404) throw new Error("The model management service is not available in this environment.");
    throw new Error(`Request failed (${response.status}). Please retry.`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  candidates: () => get<{ items: Candidate[] }>("/api/v1/ai/model-candidates"),
  evaluations: () => get<{ items: Evaluation[] }>("/api/v1/ai/model-evaluations"),
  recommendations: (datasetVersion: string) =>
    get<RecommendationReport>(`/api/v1/ai/model-recommendations?dataset_version=${encodeURIComponent(datasetVersion)}`),
  researchCoverage: (requestId: string, businessId: string) =>
    get<TIAResearchCoverageResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-coverage?business_id=${encodeURIComponent(businessId)}`,
      {
        401: "Sign in with an authorized Owner session to view TIA research coverage.",
        403: "The current session is not authorized to read this TIA request or Business scope.",
        404: "The TIA research-coverage API is not mounted in this environment.",
        503: "D03 Research is unavailable or the exact-scope read could not be completed. No partial coverage data was returned.",
      },
    ),
};


export type TIATradeRequest = {
  request_id: string;
  scope: { group_id: string; company_id: string | null; business_id: string };
  title: string;
  buyer_mode: string;
  product: { product_name: string; grade_or_intended_use: string | null; other_requirements: string[] };
  target_countries: string[];
  annual_quantity_tonnes: string | null;
  destination_ports: string[];
  trade_type: string;
  supplier_countries: string[];
  origin_countries: string[];
  buyer_country: string | null;
  destination_country: string | null;
  transit_countries: string[];
  selected_operational_modules: string[];
  open_questions: string[];
  status: string;
  version: number;
  created_at: string;
  completeness: { missing_fields: string[]; open_questions: string[] };
};

export type TIADiscoveryCandidate = {
  candidate_id: string; request_id: string; legal_name: string; country: string;
  roles: string[]; source_url: string; source_name: string; discovered_at: string;
  website_url: string | null; status: string;
};

export type TIATradeRequestInput = {
  scope: { group_id: string; company_id?: string | null; business_id: string };
  title: string;
  buyer_mode: "buyer_first" | "seller_first" | "balanced";
  product: { product_name: string; grade_or_intended_use?: string | null };
  trade_type: "export" | "import" | "cross_trade" | "unspecified";
  supplier_countries: string[];
  origin_countries: string[];
  target_countries: string[];
  transit_countries: string[];
  buyer_country?: string | null;
  destination_country?: string | null;
  destination_ports: string[];
};

export class TIAResearchAttemptAlreadyClaimedError extends Error {
  readonly runId: string;

  constructor(runId: string) {
    super(`Retry attempt ${runId} has already been claimed. Refresh run history; this response does not indicate completion.`);
    this.name = "TIAResearchAttemptAlreadyClaimedError";
    this.runId = runId;
  }
}

function csrfToken(): string {
  const prefix = "__Host-ai_group_csrf=";
  const cookie = document.cookie.split(";").map(item => item.trim()).find(item => item.startsWith(prefix));
  if (!cookie) throw new Error("A valid Foundation session and CSRF cookie are required for this action.");
  return decodeURIComponent(cookie.slice(prefix.length));
}

async function post<T>(path: string, body: unknown, statusMessages: Partial<Record<number, string>> = {}): Promise<T> {
  const token = csrfToken();
  const response = await fetch(path, {
    method: "POST", credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", "Content-Type": "application/json", "x-csrf-token": token },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    if (statusMessages[response.status]) throw new Error(statusMessages[response.status]);
    if (response.status === 401) throw new Error("Sign in with an authorized Foundation account to continue.");
    if (response.status === 403) throw new Error("Foundation denied this action or its CSRF check failed.");
    if (response.status === 404) throw new Error("The TIA API is not mounted in this environment.");
    if (response.status === 409) throw new Error("The record changed or conflicts with an existing record. Refresh and retry.");
    throw new Error(`Request failed (${response.status}). Please review the supplied fields.`);
  }
  return response.json() as Promise<T>;
}

async function postWithIdempotency<T>(
  path: string, body: unknown, idempotencyKey: string,
  statusMessages: Partial<Record<number, string>> = {},
): Promise<T> {
  const token = csrfToken();
  if (!idempotencyKey.trim() || idempotencyKey.length > 256) {
    throw new Error("A valid Idempotency-Key is required for this action.");
  }
  const response = await fetch(path, {
    method: "POST", credentials: "same-origin", cache: "no-store",
    headers: {
      Accept: "application/json", "Content-Type": "application/json",
      "x-csrf-token": token, "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    if (response.status === 409) {
      let payload: unknown = null;
      try { payload = await response.json(); } catch { /* retain the status-based fallback */ }
      const detail = payload && typeof payload === "object"
        ? (payload as { detail?: unknown }).detail : null;
      if (detail && typeof detail === "object") {
        const value = detail as { code?: unknown; run_id?: unknown };
        if (value.code === "tia_research_attempt_already_claimed"
          && typeof value.run_id === "string" && value.run_id.trim()) {
          throw new TIAResearchAttemptAlreadyClaimedError(value.run_id);
        }
      }
      if (statusMessages[409]) throw new Error(statusMessages[409]);
      throw new Error("The request changed or the idempotency key conflicts. Refresh before retrying.");
    }
    if (statusMessages[response.status]) throw new Error(statusMessages[response.status]);
    if (response.status === 401) throw new Error("Sign in with an authorized Foundation account to continue.");
    if (response.status === 403) throw new Error("Foundation denied this action or its CSRF check failed.");
    if (response.status === 404) throw new Error("The TIA API is not mounted in this environment.");
    throw new Error(`Request failed (${response.status}). Please review the supplied fields.`);
  }
  return response.json() as Promise<T>;
}

export const tiaApi = {
  planResearchDesk: (requestId: string, businessId: string) =>
    post<TIAResearchDeskPlanResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/plan?business_id=${encodeURIComponent(businessId)}`,
      {},
      { 401: "Sign in with an authorized Foundation session to plan Research Desk discovery.",
        403: "The current session cannot plan research for this request or Business scope.",
        503: "Research Desk planning is unavailable in this environment." },
    ),
  prepareResearchDisclosure: (requestId: string, businessId: string, idempotencyKey: string) =>
    postWithIdempotency<TIAResearchDeskDisclosureResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/disclosure?business_id=${encodeURIComponent(businessId)}`,
      {}, idempotencyKey,
      { 401: "Sign in with an authorized Foundation session to prepare research disclosure.",
        403: "The current session cannot prepare disclosure for this request or Business scope.",
        503: "Research disclosure preparation is unavailable in this environment." },
    ),
  decideResearchDisclosure: (approvalRequestId: string, businessId: string, approved: boolean, reason = "") =>
    post<{ approval_request_id: string; status: string; approver_id: string | null; decision_reason: string }>(
      `/api/v1/tia/research-disclosures/${encodeURIComponent(approvalRequestId)}/decision?business_id=${encodeURIComponent(businessId)}`,
      { approved, reason },
      { 401: "Sign in with the authorized Owner session to decide this disclosure.",
        403: "Only the authenticated Owner can decide a search disclosure.",
        404: "The exact Business-scoped search disclosure was not found.",
        409: "This disclosure is no longer in a decidable state or its evidence is unavailable." },
    ),
  runResearchDesk: (requestId: string, businessId: string, idempotencyKey: string) =>
    postWithIdempotency<TIAResearchDeskRunResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/run?business_id=${encodeURIComponent(businessId)}`,
      {}, idempotencyKey,
      { 401: "Sign in with an authorized Foundation session to execute Research Desk search.",
        403: "The current session cannot execute research for this request or Business scope.",
        409: "The request changed or this execution key was already used with different inputs.",
        503: "Governed Research Desk execution is unavailable in this environment." },
    ),
  prepareResearchRetry: (requestId: string, businessId: string, priorRunId: string,
    queryIds: string[], idempotencyKey: string) =>
    postWithIdempotency<TIAResearchDeskDisclosureResponse & { prior_run_id: string }>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/retry-disclosure?business_id=${encodeURIComponent(businessId)}`,
      { prior_run_id: priorRunId, query_ids: queryIds }, idempotencyKey,
      { 401: "Sign in with an authorized Foundation session to prepare retry disclosure.",
        403: "The current session cannot prepare this retry in the selected Business scope.",
        409: "The request or prior run changed. Refresh run history before retrying.",
        503: "Persisted Research Run Coverage is required for exact retry." },
    ),
  runResearchRetry: (requestId: string, businessId: string, priorRunId: string,
    queryIds: string[], idempotencyKey: string) =>
    postWithIdempotency<TIAResearchDeskRunResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/retry?business_id=${encodeURIComponent(businessId)}`,
      { prior_run_id: priorRunId, query_ids: queryIds }, idempotencyKey,
      { 401: "Sign in with an authorized Foundation session to execute a retry.",
        403: "The current session cannot execute this retry in the selected Business scope.",
        409: "The request or retry inputs changed. Refresh before retrying.",
        503: "Governed Research Desk retry is unavailable in this environment." },
    ),
  researchAttempts: (requestId: string, businessId: string, limit = 200) =>
    get<TIAResearchAttemptEventList>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/attempts?business_id=${encodeURIComponent(businessId)}&limit=${limit}`,
      {
        401: "Sign in with an authorized Foundation session to view research attempt history.",
        403: "The current session cannot read this request or Business scope.",
        404: "The Research Desk attempt-history API is not mounted in this environment.",
        503: "Research Run attempt history is unavailable in this runtime.",
      },
    ),
  researchRuns: (requestId: string, businessId: string, limit = 50) =>
    get<TIAResearchRunCoverageList>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/research-desk/runs?business_id=${encodeURIComponent(businessId)}&limit=${limit}`,
      {
        401: "Sign in with an authorized Foundation session to view Research Desk runs.",
        403: "The current session cannot read this request or Business scope.",
        404: "The Research Desk run-history API is not mounted in this environment.",
        503: "Research Run Coverage is unavailable or the exact-scope read could not be completed.",
      },
    ),
  linkD03Project: (requestId: string, businessId: string, projectId: string) =>
    post<TIAD03ProjectLinkResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/d03-project-link?business_id=${encodeURIComponent(businessId)}`,
      { project_id: projectId },
      {
        401: "Sign in with the authorized Owner session to link a D03 project.",
        403: "Only the authenticated Owner can create a TIA-to-D03 project link.",
        404: "The exact TIA request was not found in this Business scope.",
        409: "The D03 project is not active in this scope or this request version is already linked elsewhere.",
        503: "D03 project linking is not configured.",
      },
    ),
  d03ReceiptBindingHistory: (
    requestId: string, counterpartyId: string, businessId: string, limit = 200,
  ) => get<TIAD03ReceiptBindingHistoryResponse>(
    `/api/v1/tia/requests/${encodeURIComponent(requestId)}/counterparties/${encodeURIComponent(counterpartyId)}/d03-receipt-bindings?business_id=${encodeURIComponent(businessId)}&limit=${limit}`,
    {
      401: "Sign in with the authenticated Foundation Owner session to view D03 receipt history.",
      403: "D03 byte-read receipt history is restricted to the project Owner.",
      404: "The exact TIA request or counterparty was not found in this Business scope.",
      503: "D03 receipt-binding history is not configured in this runtime.",
    },
  ),
  previewCapabilityEvidenceProvenance: (
    requestId: string, businessId: string, payload: TIACapabilityEvidenceProvenanceInput,
  ) => post<TIACapabilityEvidenceProvenanceResponse>(
    `/api/v1/tia/requests/${encodeURIComponent(requestId)}/capability-evidence-provenance?business_id=${encodeURIComponent(businessId)}`,
    payload,
    {
      401: "Sign in with an authorized Foundation session to compare TIA evidence with D03 provenance.",
      403: "The current session cannot read this counterparty or D03 evidence in the selected Business scope.",
      404: "The exact TIA evidence record or counterparty was not found.",
      409: "The exact D03 evidence page could not be completed for provenance matching.",
      503: "D03 capability provenance preview is unavailable.",
    },
  ),
  d03ProjectEvidence: (requestId: string, businessId: string, pageSize = 50, cursor?: string) =>
    get<TIAD03ProjectEvidenceResponse>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/d03-evidence?business_id=${encodeURIComponent(businessId)}&page_size=${pageSize}${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`,
      {
        401: "Sign in with an authorized Foundation session to read D03 evidence.",
        403: "The current session cannot read this TIA request or Business scope.",
        404: "The TIA request or D03 evidence endpoint was not found.",
        409: "No exact current D03 project/evidence link could be read for this request version.",
        503: "D03 evidence is unavailable.",
      },
    ),
  requests: (businessId: string) =>
    get<{ items: TIATradeRequest[]; count: number }>(
      `/api/v1/tia/requests?business_id=${encodeURIComponent(businessId)}&limit=200`,
      { 401: "Sign in with an authorized Foundation session to view TIA requests.", 403: "The current session cannot read this Business scope.", 503: "Foundation identity or TIA composition is unavailable." },
    ),
  createRequest: (payload: TIATradeRequestInput) =>
    post<TIATradeRequest>("/api/v1/tia/requests", payload),
  productRequirements: (
    requestId: string, businessId: string,
    stage: TIAProductRequirementsStage = "initial_discovery",
  ) =>
    get<TIAProductRequirementsAssessment>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/product-requirements?business_id=${encodeURIComponent(businessId)}&stage=${encodeURIComponent(stage)}`,
      {
        401: "Sign in with an authorized Foundation session to assess product requirements.",
        403: "The current session is not authorized to read this request or Business scope.",
        404: "The TIA product-requirements API is not mounted in this environment.",
      },
    ),
  discoveryCandidates: (requestId: string, businessId: string) =>
    get<{ items: TIADiscoveryCandidate[]; count: number }>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/discovery-candidates?business_id=${encodeURIComponent(businessId)}&limit=200`,
      { 401: "Sign in with an authorized Foundation session to view discovery candidates.", 403: "The current session cannot read this request or Business scope.", 404: "The TIA request or discovery-candidate API was not found.", 503: "Foundation identity or TIA composition is unavailable." },
    ),
  decideCandidate: (requestId: string, candidateId: string, businessId: string, decision: "accept" | "reject") =>
    post<{ candidate_id: string; request_id: string; status: string; counterparty_id: string | null }>(
      `/api/v1/tia/requests/${encodeURIComponent(requestId)}/discovery-candidates/${encodeURIComponent(candidateId)}/decision?business_id=${encodeURIComponent(businessId)}`,
      { decision },
    ),
};


export type TIAClaimAssessmentRecord = {
  assessment_id: string;
  scope: { group_id: string; company_id: string | null; business_id: string };
  subject_type: string; subject_id: string; claim_key: string;
  classification: "confirmed" | "corroborated" | "unverified" | "conflicting" | "outdated" | "rejected";
  evidence_ids: string[]; rationale: string; assessed_by: string; assessed_at: string;
};
export type TIAClaimAssessmentInput = {
  scope: { group_id: string; company_id?: string | null; business_id: string };
  subject_type: "counterparty"; subject_id: string; claim_key: string;
  classification: TIAClaimAssessmentRecord["classification"];
  evidence_ids: string[]; rationale: string;
};
export type TIAEvidenceRecord = {
  evidence_id: string; subject_type: string; subject_id: string; claim_key: string;
  source_url: string; source_name: string; collected_at: string; observation: string;
  polarity: string; source_published_at: string | null; source_context: string;
};
export type TIAVerificationRecord = {
  check_id: string; counterparty_id: string; criterion_key: string; outcome: string;
  evidence_ids: string[]; rationale: string; reviewed_by: string; reviewed_at: string;
};
export type TIARFQRecord = {
  rfq_id: string; request_id: string; counterparty_id: string; subject: string;
  body: string; status: string; approval_request_id: string | null;
  requested_quantity_tonnes: string; requested_delivery_terms: string; destination_port: string;
};

export type TIAEvidenceInput = {
  scope: { group_id: string; company_id?: string | null; business_id: string };
  subject_type: "counterparty";
  subject_id: string;
  claim_key: string;
  source_url: string;
  source_name: string;
  collected_at: string;
  observation: string;
  polarity: "supports" | "contradicts" | "neutral";
};
export type TIAVerificationInput = {
  criterion_key: string;
  outcome: "confirmed" | "not_confirmed" | "inconclusive";
  evidence_ids: string[];
  rationale: string;
};
export type TIARFQInput = {
  scope: { group_id: string; company_id?: string | null; business_id: string };
  request_id: string;
  counterparty_id: string;
  subject: string;
  body: string;
  requested_quantity_tonnes: string;
  requested_delivery_terms: string;
  destination_port: string;
  requested_documents: string[];
};

export const tiaCommercialApi = {
  listEvidence: (counterpartyId: string, businessId: string) =>
    get<{ items: TIAEvidenceRecord[]; count: number }>(
      `/api/v1/tia/counterparties/${encodeURIComponent(counterpartyId)}/evidence?business_id=${encodeURIComponent(businessId)}&limit=200`,
      { 401: "Sign in with an authorized Foundation session to view counterparty evidence.", 403: "The current session cannot read this counterparty or Business scope.", 404: "The counterparty was not found in this Business scope." },
    ),
  listClaimAssessments: (counterpartyId: string, businessId: string) =>
    get<{ items: TIAClaimAssessmentRecord[]; count: number }>(
      `/api/v1/tia/counterparties/${encodeURIComponent(counterpartyId)}/claim-assessments?business_id=${encodeURIComponent(businessId)}&limit=200`,
      { 401: "Sign in with an authorized Foundation session to view claim assessments.", 403: "The current session cannot read this counterparty or Business scope.", 404: "The counterparty was not found in this Business scope." },
    ),
  assessClaim: (payload: TIAClaimAssessmentInput, idempotencyKey: string) =>
    postWithIdempotency<TIAClaimAssessmentRecord>(
      "/api/v1/tia/claim-assessments", payload, idempotencyKey,
      { 403: "Claim assessments can be recorded only by the authenticated Owner.", 409: "This assessment key was already used with different content. Refresh and create a new assessment." },
    ),
  addEvidence: (payload: TIAEvidenceInput) =>
    post<TIAEvidenceRecord>("/api/v1/tia/evidence", payload),
  listVerifications: (counterpartyId: string, businessId: string) =>
    get<{ items: TIAVerificationRecord[]; count: number }>(
      `/api/v1/tia/counterparties/${encodeURIComponent(counterpartyId)}/verifications?business_id=${encodeURIComponent(businessId)}&limit=200`,
      { 401: "Sign in with an authorized Foundation session to view verification checks.", 403: "The current session cannot read this counterparty or Business scope.", 404: "The counterparty was not found in this Business scope." },
    ),
  recordVerification: (counterpartyId: string, businessId: string, payload: TIAVerificationInput) =>
    post<TIAVerificationRecord>(
      `/api/v1/tia/counterparties/${encodeURIComponent(counterpartyId)}/verifications?business_id=${encodeURIComponent(businessId)}`,
      payload,
    ),
  createRFQ: (payload: TIARFQInput) =>
    post<TIARFQRecord>("/api/v1/tia/rfqs", payload),
  submitRFQForApproval: (rfqId: string, businessId: string) =>
    post<TIARFQRecord>(
      `/api/v1/tia/rfqs/${encodeURIComponent(rfqId)}/submit-for-approval?business_id=${encodeURIComponent(businessId)}`,
      {},
    ),
};

export type TIAOfferRecord = {
  offer_id: string; request_id: string; counterparty_id: string;
  scope: { group_id: string; company_id: string | null; business_id: string };
  source_reference: string; quoted_at: string; price_per_tonne: string; currency: string;
  quantity_min_tonnes: string; quantity_max_tonnes: string; incoterm_code: string;
  incoterm_version: string; delivery_port: string;
  quality_specs: { key: string; value: string; unit: string }[];
  source_evidence_ids: string[]; created_by: string; created_at: string;
  original_price_text: string; valid_until: string | null; payment_terms: string;
  lead_time_days: number | null; open_questions: string[]; status: string;
  version: number; updated_at: string;
};
export type TIAOfferInput = {
  scope: { group_id: string; company_id?: string | null; business_id: string };
  request_id: string; counterparty_id: string; source_reference: string; quoted_at: string;
  price_per_tonne: string; currency: string; quantity_min_tonnes: string; quantity_max_tonnes: string;
  incoterm_code: string; incoterm_version: string; delivery_port: string;
  quality_specs: { key: string; value: string; unit: string }[];
  source_evidence_ids: string[]; original_price_text: string; valid_until?: string | null;
  payment_terms: string; lead_time_days?: number | null; open_questions: string[];
};
export type TIAAnalysisResult = {
  offer_id: string; base_currency: string; status: string; base_price_per_tonne: string;
  additional_costs_per_tonne: string; total_landed_cost_per_tonne: string | null;
  missing_components: string[]; gross_margin_per_tonne: string | null;
  gross_margin_percent: string | null; assumptions: string[]; excluded_costs: string[];
};
export type TIAAnalysisInputProvenance = {
  provenance_id: string; analysis_id: string; offer_id: string; input_key: string;
  input_kind: string; value_state: "source_stated" | "assumption" | "unknown" | "not_applicable";
  value_text: string | null; unit: string | null; currency: string | null; base_currency: string | null;
  source_reference: string | null; source_evidence_ids: string[];
  source_mapping_refs?: string[];
  d03_receipt_binding_refs?: string[];
  source_observed_at: string | null; collected_at: string | null; valid_until: string | null;
  provider: string | null; assumption_rationale: string | null; recorded_by: string; recorded_at: string;
};
export type TIAAnalysisScenarioSnapshot = {
  offer_id: string; offer_source_evidence_ids: string[]; offer_price_per_tonne: string;
  offer_currency: string; offer_fx_rate_to_base: string; required_component_keys: string[];
  cost_components: { key: string; amount_per_tonne: string; currency: string; fx_rate_to_base: string }[];
  selling_price_per_tonne: string | null; selling_price_currency: string | null;
  selling_price_fx_rate_to_base: string | null; assumptions: string[]; excluded_costs: string[];
};
export type TIAOfferFactEvidenceLinkInput = {
  request_id: string; business_id: string; offer_version: number;
  fact_key: "price" | "currency" | "quantity_min" | "quantity_max" | "incoterm" |
    "delivery_port" | "quality_spec" | "quoted_at" | "valid_until" | "payment_terms" |
    "lead_time" | "other";
  fact_subkey?: string | null; fact_value_snapshot: string; evidence_id: string;
  source_locator: string; extraction_method: string;
  state?: "unassessed" | "mapping_reviewed" | "conflicting" | "outdated" | "rejected" | "unknown";
};
export type TIAAnalysisInputEvidenceLinkInput = {
  request_id: string; business_id: string; offer_version: number;
  input_key: string; input_kind: string; input_value_snapshot: string;
  evidence_id: string; source_locator: string; extraction_method: string;
  unit?: string | null; currency?: string | null; base_currency?: string | null;
  state?: "unassessed" | "mapping_reviewed" | "conflicting" | "outdated" | "rejected" | "unknown";
};
export type TIAEvidenceMappingRecord = {
  link_id: string; offer_id: string; offer_version: number; evidence_id: string;
  source_locator: string; state: string; linked_by: string; linked_at: string;
  mapping_reviewed_by: string | null; mapping_reviewed_at: string | null;
  fact_key?: string; fact_subkey?: string | null; fact_value_snapshot?: string;
  input_key?: string; input_kind?: string; input_value_snapshot?: string;
  unit?: string | null; currency?: string | null; base_currency?: string | null;
};
export type TIAEvidenceMappings = {
  offer_id: string; offer_version: number;
  fact_links: TIAEvidenceMappingRecord[];
  input_links: TIAEvidenceMappingRecord[];
};

export type TIAAnalysisRecord = {
  analysis_id: string; request_id: string;
  scope: { group_id: string; company_id: string | null; business_id: string };
  base_currency: string; analyst_id: string; analyzed_at: string;
  input_provenance: TIAAnalysisInputProvenance[];
  scenario_snapshots: TIAAnalysisScenarioSnapshot[];
  results: TIAAnalysisResult[]; ranked_offer_ids: string[]; ranking_complete: boolean;
};
export type TIARiskReviewInput = {
  disposition: "proceed_to_next_review" | "hold_for_clarification" | "reject_offer";
  rationale: string;
  flags: { risk_key: string; severity: "low" | "medium" | "high" | "critical" | "unknown";
    rationale: string; evidence_ids: string[]; mitigation: string }[];
};
export type TIARiskReviewRecord = {
  review_id: string; offer_id: string; reviewer_id: string; reviewed_at: string;
  disposition: string; rationale: string;
  flags: { risk_key: string; severity: string; rationale: string; evidence_ids: string[]; mitigation: string }[];
};
export type TIAReportRecord = {
  report_id: string; request_id: string; title: string; generated_at: string;
  sections: { heading: string; body: string; evidence_ids: string[] }[];
  counterparty_ids: string[]; rfq_ids: string[]; offer_ids: string[];
  verification_check_ids: string[]; analysis_ids: string[]; risk_review_ids: string[];
  evidence_ids: string[]; open_items: string[]; limitations: string[]; markdown: string;
};

export const tiaOfferAnalysisApi = {
  listOffers: (requestId: string, businessId: string) =>
    get<{ items: TIAOfferRecord[]; count: number }>(
      `/api/v1/tia/offers?request_id=${encodeURIComponent(requestId)}&business_id=${encodeURIComponent(businessId)}&limit=200`,
    ),
  receiveOffer: (payload: TIAOfferInput) =>
    post<TIAOfferRecord>("/api/v1/tia/offers", payload),
  listEvidenceMappings: (offerId: string, requestId: string, businessId: string) =>
    get<TIAEvidenceMappings>(
      `/api/v1/tia/offers/${encodeURIComponent(offerId)}/evidence-mappings?request_id=${encodeURIComponent(requestId)}&business_id=${encodeURIComponent(businessId)}`,
    ),
  recordOfferFactEvidenceLink: (offerId: string, payload: TIAOfferFactEvidenceLinkInput) =>
    post<TIAEvidenceMappingRecord>(
      `/api/v1/tia/offers/${encodeURIComponent(offerId)}/fact-evidence-links`,
      payload,
    ),
  recordAnalysisInputEvidenceLink: (offerId: string, payload: TIAAnalysisInputEvidenceLinkInput) =>
    post<TIAEvidenceMappingRecord>(
      `/api/v1/tia/offers/${encodeURIComponent(offerId)}/analysis-input-evidence-links`,
      payload,
    ),
  analyze: (requestId: string, businessId: string, scenario: {
    offer_id: string; base_currency: string; offer_fx_rate_to_base: string;
    required_component_keys: string[];
    cost_components: { key: string; amount_per_tonne: string; currency: string; fx_rate_to_base: string }[];
    selling_price_per_tonne?: string | null; selling_price_currency?: string | null;
    selling_price_fx_rate_to_base?: string | null; assumptions: string[]; excluded_costs: string[];
  }) =>
    post<TIAAnalysisRecord>(
      `/api/v1/tia/analyses?request_id=${encodeURIComponent(requestId)}&business_id=${encodeURIComponent(businessId)}`,
      { scenarios: [scenario] },
    ),
  readAnalysis: (analysisId: string, businessId: string) =>
    get<TIAAnalysisRecord>(
      `/api/v1/tia/analyses/${encodeURIComponent(analysisId)}?business_id=${encodeURIComponent(businessId)}`,
      {
        401: "Sign in with an authorized Foundation session to read a saved commercial analysis.",
        403: "The current session is not authorized to read this analysis in the selected Business scope.",
        404: "The analysis was not found in the selected Business scope.",
        503: "The TIA analysis read service is unavailable. No analysis data was returned.",
      },
    ),
  recordRiskReview: (offerId: string, businessId: string, payload: TIARiskReviewInput) =>
    post<TIARiskReviewRecord>(
      `/api/v1/tia/offers/${encodeURIComponent(offerId)}/risk-reviews?business_id=${encodeURIComponent(businessId)}`,
      payload,
    ),
  generateReport: (requestId: string, businessId: string, additionalOpenItems: string[]) =>
    post<TIAReportRecord>(
      `/api/v1/tia/reports?business_id=${encodeURIComponent(businessId)}`,
      { request_id: requestId, additional_open_items: additionalOpenItems },
    ),
};
