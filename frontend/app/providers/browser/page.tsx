import { BrowserProviderPanel } from "@/components/BrowserProviderPanel";
import { AvailabilityResult, BrowserProviderRun, BrowserProviderStatus, getJson } from "@/lib/api";

const emptyStatus: BrowserProviderStatus = {
  enabled: false,
  active_provider: "flyingblue",
  provider: {
    provider_name: "Flying Blue Browser",
    enabled: false,
    status: "disabled",
    message: "Browser automation is disabled by default."
  },
  rate_limit: {
    provider_name: "Flying Blue Browser",
    searches_used_today: 0,
    daily_limit: 100,
    remaining_today: 100,
    max_searches_per_run: 20,
    min_delay_seconds: 30,
    max_delay_seconds: 60
  },
  last_run: null,
  saved_search_count: 0,
  warning: "Results are estimated. Confirm on SAS before booking."
};

export default async function BrowserProviderPage() {
  const [status, runs, results] = await Promise.all([
    getJson<BrowserProviderStatus>("/api/providers/browser/status", emptyStatus),
    getJson<BrowserProviderRun[]>("/api/providers/browser/runs", []),
    getJson<AvailabilityResult[]>("/api/providers/browser/results", [])
  ]);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Browser Provider</h1>
          <p>Local headed browser automation with strict limits and EuroBonus booking-status labeling.</p>
        </div>
      </div>
      <BrowserProviderPanel initialStatus={status} initialRuns={runs} initialResults={results} />
    </>
  );
}
