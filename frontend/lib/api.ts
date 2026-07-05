export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Destination = {
  airport_code: string;
  name: string;
  region: string;
  tropical_score: number;
  active: boolean;
};

export type Segment = {
  origin: string;
  destination: string;
  airline?: string;
  flight_number?: string;
  cabin?: string;
};

export type AvailabilityResult = {
  id: number;
  origin: string;
  destination: string;
  departure_date: string;
  return_date?: string | null;
  cabin: string;
  seats: number | null;
  points?: number | null;
  taxes?: number | null;
  airline?: string | null;
  flight_numbers?: string | null;
  source: string;
  checked_at: string;
  freshness: string;
  confidence: string;
  eurobonus_status: "confirmed" | "likely" | "partner_signal_only" | "unknown" | "not_bookable";
  mixed_cabin: boolean;
  notes?: string | null;
  segments: Segment[];
  value_label: string;
  companion_voucher_note?: string | null;
  fly_premium_hint?: string | null;
  confirm_on_sas_reminder?: string | null;
};

export type ExpandedRoute = {
  origin: string;
  destination: string;
  destination_name: string;
  region: string;
  via_airport?: string | null;
  route_type: string;
  stops: number;
  airports: string[];
};

export type SavedSearch = {
  id: number;
  name?: string | null;
  origins: string[];
  destinations: string[];
  regions: string[];
  start_date: string;
  end_date: string;
  cabin: string;
  passengers: number;
  min_seats: number;
  max_points?: number | null;
  trip_type: string;
};

export type Alert = {
  id: number;
  name: string;
  origins: string[];
  destinations: string[];
  regions: string[];
  start_date: string;
  end_date: string;
  cabin: string;
  min_seats: number;
  max_points?: number | null;
  freshness_requirement: string;
  active: boolean;
  hit_count: number;
};

export type Dashboard = {
  best_current_finds: AvailabilityResult[];
  new_availability: AvailabilityResult[];
  saved_searches: SavedSearch[];
  active_alerts: Alert[];
  routes_checked_recently: string[];
  stale_routes: string[];
  provider_status: Array<{ provider_name: string; status: string; mode: string }>;
  last_provider_run?: Record<string, unknown> | null;
  counts: {
    searches: number;
    availability_results: number;
    active_alerts: number;
    alert_hits: number;
  };
};

export type AdminStatus = {
  number_of_searches: number;
  number_of_availability_results: number;
  active_alerts: number;
  alert_hits_sent: number;
  provider_status: Array<{ provider_name: string; status: string; mode: string }>;
  last_provider_run?: Record<string, unknown> | null;
  stale_routes: string[];
  failed_jobs: Record<string, unknown>[];
  recent_errors: string[];
  browser_provider?: BrowserProviderStatus;
};

export type BrowserProviderRun = {
  id: number;
  provider_name: string;
  started_at: string;
  finished_at?: string | null;
  status: string;
  results_found: number;
  error_message?: string | null;
  searches_attempted: number;
  searches_succeeded: number;
  searches_failed: number;
  manual_action_required: boolean;
  screenshot_path?: string | null;
  html_snapshot_path?: string | null;
  provider_errors_json: string;
};

export type BrowserRateLimit = {
  provider_name: string;
  searches_used_today: number;
  daily_limit: number;
  remaining_today: number;
  max_searches_per_run: number;
  min_delay_seconds: number;
  max_delay_seconds: number;
};

export type BrowserProviderStatus = {
  enabled: boolean;
  active_provider: string;
  provider: {
    provider_name: string;
    enabled: boolean;
    status: string;
    message?: string;
    headless?: boolean;
    profile_dir?: string;
  };
  rate_limit: BrowserRateLimit;
  last_run?: BrowserProviderRun | null;
  saved_search_count: number;
  provider_config?: Record<string, unknown>;
  warning: string;
};

export async function getJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
    if (!response.ok) {
      throw new Error(await response.text());
    }
    return (await response.json()) as T;
  } catch {
    return fallback;
  }
}

export async function sendJson<T>(path: string, method: "POST" | "PUT" | "PATCH", body?: unknown): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return (await response.json()) as T;
}

export function queryString(params: Record<string, string | number | null | undefined>): string {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      query.set(key, String(value));
    }
  });
  const text = query.toString();
  return text ? `?${text}` : "";
}

export function formatPoints(points?: number | null): string {
  return points ? `${points.toLocaleString("en-US")} pts` : "Unknown";
}

export function formatMoney(value?: number | null): string {
  return value ? `${value.toLocaleString("en-US")} SEK` : "Unknown";
}
