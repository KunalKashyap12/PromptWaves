export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export interface Citation {
  doc_id: string;
  char_start: number;
  char_end: number;
  quote: string;
}

export interface Forecast {
  company: string;
  probability: number;
  direction: "up" | "down" | "neutral";
  horizon_weeks: number;
  resolves_on: string;
  thesis: string;
  citations: Citation[];
  evidence_status: "verified" | "insufficient";
}

export interface PortfolioPosition {
  company: string;
  short_name: string;
  weight_pct: number;
  sector: string;
  decision: "accepted" | "trimmed" | "rejected";
  reasons: string[];
}

export interface PortfolioRisk {
  positions: PortfolioPosition[];
  sector_exposure_pct: Record<string, number>;
  cash_pct: number;
  invested_pct: number;
  max_drawdown_pct: number;
  stress_tests_pct: Record<string, number>;
}

export interface Scoreboard {
  citation_faithfulness: number;
  manipulation_precision: number;
  manipulation_recall: number;
  portfolio_sharpe: number;
  maximum_drawdown_pct: number;
  worst_stress_pct: number;
  cost_per_run_usd: number;
  total_tokens: number;
  mode: string;
  weights: Record<string, number>;
}

export interface OverviewResponse {
  generated_for: string;
  horizon_weeks: number;
  using_snapshot: boolean;
  llm_fallback: boolean;
  index: {
    symbol: string;
    name: string;
    price: number;
    return_4w: number;
    timestamp: string;
  };
  forecasts: Forecast[];
  portfolio: PortfolioRisk;
  trust: {
    verified: number;
    quarantined: number;
    unverified: number;
  };
  disclosure: string;
  scoreboard: Scoreboard;
}

export interface CompanySummary {
  company: string;
  short_name: string;
  sector: string;
  last_close: number;
  return_4w: number;
  excess_return_4w: number;
  probability: number;
  direction: "up" | "down" | "neutral";
  resolves_on: string;
}

export interface DebateArgument {
  role: "bull" | "bear" | "quant";
  position: "supports" | "opposes" | "neutral";
  claim: string;
  citations: Citation[];
}

export interface CompanyResearch {
  company: string;
  forecast: Forecast;
  debate: {
    thesis: string;
    what_would_change_mind: string;
    confidence_label: "thin" | "moderate";
    arguments: DebateArgument[];
  };
  explanation: {
    what: string;
    why: string;
    risk: string;
    ignored: string;
    hindi: {
      what: string;
      why: string;
      risk: string;
    };
  };
}

export interface EvidencePassage {
  doc_id: string;
  company: string;
  source: string;
  timestamp: string;
  kind: string;
  text: string;
  citation: Citation;
}

export interface DocumentDetail {
  doc_id: string;
  source: string;
  url_or_symbol: string;
  timestamp: string;
  text: string;
}

export interface ExcludedItem {
  item: {
    id: string;
    company: string;
    kind: string;
    title: string;
    text: string;
    source: string;
    timestamp: string;
    source_tier: number;
  };
  status: "unverified" | "suspected-fake" | "quarantined";
  reasons: string[];
}

export interface FeedAnalysis {
  item: ExcludedItem["item"];
  status: "verified" | "unverified" | "suspected-fake" | "quarantined";
  reasons: string[];
  affected_companies: string[];
  steps: string[];
  before: Forecast[];
  after: Forecast[];
}

export interface DataSourceInfo {
  name: string;
  kind: string;
  supplies: string;
  terms: string;
  citation_format: string;
}

export interface StoredDocument {
  doc_id: string;
  company: string;
  kind: string;
  source: string;
  source_tier: number;
  url_or_symbol: string;
  as_of: string;
  content_hash: string;
  text: string;
}

export interface LedgerEntry {
  created_at: string;
  company: string;
  horizon_weeks: number;
  resolves_on: string;
  probability: number;
  direction: string;
  inputs_hash: string;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  overview: () => fetchJson<OverviewResponse>("/api/overview"),
  companies: () => fetchJson<CompanySummary[]>("/api/companies"),
  research: (company: string) =>
    fetchJson<CompanyResearch>(`/api/research/${encodeURIComponent(company)}`),
  evidence: (company: string) =>
    fetchJson<EvidencePassage[]>(`/api/evidence/${encodeURIComponent(company)}`),
  document: (docId: string) =>
    fetchJson<DocumentDetail>(`/api/document/${encodeURIComponent(docId)}`),
  documents: () => fetchJson<StoredDocument[]>("/api/documents"),
  excluded: () => fetchJson<ExcludedItem[]>("/api/excluded"),
  sources: () => fetchJson<DataSourceInfo[]>("/api/sources"),
  ledger: () => fetchJson<LedgerEntry[]>("/api/ledger"),
  refreshMarket: () =>
    fetchJson<{ refreshed: boolean; cutoff: string }>("/api/market/refresh", {
      method: "POST",
    }),
  analyzeFeedItem: async (item: ExcludedItem["item"]): Promise<FeedAnalysis> => {
    await fetchJson("/feed/items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(item),
    });
    return fetchJson<FeedAnalysis>("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(item),
    });
  },
};
