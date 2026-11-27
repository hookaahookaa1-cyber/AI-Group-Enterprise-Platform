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

async function get<T>(path: string): Promise<T> {
  const response = await fetch(path, {
    method: "GET", credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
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
};
