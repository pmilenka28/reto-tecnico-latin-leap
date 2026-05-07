export type Candidate = {
  url: string;
  name: string;
  title: string;
  source_name: string;
  source_url: string;
  summary: string;
  country: string;
  stage: string;
  sector: string;
  score: number;
  reasons: string;
  action: string;
  published_at: string;
  detected_at: string;
  updated_at: string;
};

export type Stats = {
  total: number;
  priority: number;
  qualified: number;
  mandate_possible: number;
  monthly_lift_target: number;
};

export type Scan = {
  id: number;
  scanned_at: string;
  sources_scanned: number;
  raw_items: number;
  candidates: number;
  errors: string;
};

export type ScanState = {
  scanning: boolean;
  last_status: string;
  last_error: string | null;
};

export type CandidateFilters = {
  minScore: number;
  q: string;
  country: string;
  stage: string;
  sector: string;
};

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function getStats() {
  return getJson<Stats>("/api/stats");
}

export function getState() {
  return getJson<ScanState>("/api/state");
}

export function getScans() {
  return getJson<Scan[]>("/api/scans");
}

export function getCandidates(filters: CandidateFilters) {
  const params = new URLSearchParams({
    min_score: String(filters.minScore),
    limit: "200",
  });
  if (filters.q) params.set("q", filters.q);
  if (filters.country) params.set("country", filters.country);
  if (filters.stage) params.set("stage", filters.stage);
  if (filters.sector) params.set("sector", filters.sector);
  return getJson<Candidate[]>(`/api/candidates?${params.toString()}`);
}

export async function runScan() {
  const response = await fetch("/api/scan?wait=true", { method: "POST" });
  if (!response.ok) {
    throw new Error(`Scan failed: ${response.status}`);
  }
  return response.json();
}
