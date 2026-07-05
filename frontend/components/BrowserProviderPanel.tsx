"use client";

import { useState } from "react";
import { FlaskConical, Play, RefreshCcw } from "lucide-react";

import { AvailabilityResult, BrowserProviderRun, BrowserProviderStatus, sendJson } from "@/lib/api";
import { Badge } from "./Badges";
import { ResultTable } from "./ResultTable";

type Props = {
  initialStatus: BrowserProviderStatus;
  initialRuns: BrowserProviderRun[];
  initialResults: AvailabilityResult[];
};

function statusTone(status: string): "green" | "amber" | "red" | "blue" | "neutral" {
  if (["ready", "completed"].includes(status)) return "green";
  if (["completed_with_results", "completed_no_results"].includes(status)) return "green";
  if (["running"].includes(status)) return "blue";
  if (["disabled", "login_required", "manual_action_required", "rate_limited", "provider_config_missing"].includes(status)) return "amber";
  if (["captcha_or_block_detected", "failed", "provider_selector_failed", "provider_failed"].includes(status)) return "red";
  return "neutral";
}

export function BrowserProviderPanel({ initialStatus, initialRuns, initialResults }: Props) {
  const [status, setStatus] = useState(initialStatus);
  const [runs, setRuns] = useState(initialRuns);
  const [results, setResults] = useState(initialResults);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function refresh() {
    const [nextStatus, nextRuns, nextResults] = await Promise.all([
      fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/providers/browser/status`, { cache: "no-store" }).then((r) => r.json()),
      fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/providers/browser/runs`, { cache: "no-store" }).then((r) => r.json()),
      fetch(`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/providers/browser/results`, { cache: "no-store" }).then((r) => r.json())
    ]);
    setStatus(nextStatus);
    setRuns(nextRuns);
    setResults(nextResults);
  }

  async function runSavedSearches() {
    setBusy(true);
    setMessage(null);
    try {
      const response = await sendJson<{ run: BrowserProviderRun; results_saved: number; alert_hits_created: number }>("/api/providers/browser/run", "POST");
      setMessage(`Run finished with status ${response.run.status}; ${response.results_saved} result(s), ${response.alert_hits_created} alert hit(s).`);
      await refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Browser provider run failed.");
    } finally {
      setBusy(false);
    }
  }

  async function runFirstTest() {
    setBusy(true);
    setMessage(null);
    try {
      const response = await sendJson<{ run: BrowserProviderRun; results_saved: number; alert_hits_created: number }>("/api/providers/browser/first-run", "POST");
      setMessage(`First test finished with status ${response.run.status}; ${response.results_saved} result(s), ${response.alert_hits_created} alert hit(s).`);
      await refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "First browser test failed.");
    } finally {
      setBusy(false);
    }
  }

  async function runDryRun() {
    setBusy(true);
    setMessage(null);
    try {
      const response = await sendJson<{ run: BrowserProviderRun; report: Record<string, unknown> }>("/api/providers/browser/dry-run", "POST");
      setMessage(`Dry-run finished with status ${response.run.status}. Page loaded: ${String(response.report.page_loaded ?? false)}.`);
      await refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Browser dry-run failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
      <section className="metrics">
        <div className="metric">
          <strong>{status.enabled ? "On" : "Off"}</strong>
          <span>Automation</span>
        </div>
        <div className="metric">
          <strong>{status.rate_limit.searches_used_today}</strong>
          <span>Used today</span>
        </div>
        <div className="metric">
          <strong>{status.rate_limit.daily_limit}</strong>
          <span>Daily limit</span>
        </div>
        <div className="metric">
          <strong>{status.rate_limit.max_searches_per_run}</strong>
          <span>Max per run</span>
        </div>
      </section>

      <section className="panel">
        <div className="section-heading">
          <h2>Browser Provider</h2>
          <Badge tone={statusTone(status.provider.status)}>{status.provider.status}</Badge>
        </div>
        <div className="list">
          <article className="list-row">
            <strong>{status.provider.provider_name}</strong>
            <span>{status.provider.message ?? "Local headed browser provider using a persistent local profile."}</span>
            <span>Profile: {status.provider.profile_dir ?? "Not configured"}</span>
            <span>{status.warning}</span>
          </article>
          <article className="list-row">
            <strong>First controlled test</strong>
            <span>CPH to CUR, business cabin, 2 passengers, short 2-3 day range, max 1 browser search.</span>
            <span>Local only. Browser opens visibly by default. Passwords are not stored. CAPTCHA is not bypassed.</span>
            <span>Flying Blue results are partner signals only and must be confirmed on SAS before booking.</span>
          </article>
        </div>
        {status.provider_config ? (
          <pre style={{ whiteSpace: "pre-wrap", marginTop: 14 }}>{JSON.stringify(status.provider_config, null, 2)}</pre>
        ) : null}
        <div className="actions" style={{ marginTop: 14 }}>
          <button className="button primary" onClick={runFirstTest} disabled={busy}>
            <Play size={16} aria-hidden />
            {busy ? "Running" : "Run first test search"}
          </button>
          <button className="button secondary" onClick={runDryRun} disabled={busy}>
            <FlaskConical size={16} aria-hidden />
            Dry-run provider page
          </button>
          <button className="button secondary" onClick={runSavedSearches} disabled={busy}>
            <Play size={16} aria-hidden />
            Run saved searches
          </button>
          <button className="button secondary" onClick={refresh} disabled={busy}>
            <RefreshCcw size={16} aria-hidden />
            Refresh
          </button>
          {message ? <span className="notice compact-notice">{message}</span> : null}
        </div>
      </section>

      <section className="panel">
        <div className="section-heading">
          <h2>Recent Browser Runs</h2>
          <span>{runs.length}</span>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Started</th>
                <th>Status</th>
                <th>Results</th>
                <th>Searches</th>
                <th>Error</th>
                <th>Artifacts</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run) => (
                <tr key={run.id}>
                  <td data-label="Started">{new Date(run.started_at).toLocaleString()}</td>
                  <td data-label="Status">
                    <Badge tone={statusTone(run.status)}>{run.status}</Badge>
                  </td>
                  <td data-label="Results">{run.results_found}</td>
                  <td data-label="Searches">
                    {run.searches_attempted} attempted
                    <span className="subtle">{run.searches_succeeded} succeeded / {run.searches_failed} failed</span>
                  </td>
                  <td data-label="Error">{run.error_message ?? "-"}</td>
                  <td data-label="Artifacts">
                    {run.screenshot_path ?? "-"}
                    {run.html_snapshot_path ? <span className="subtle">{run.html_snapshot_path}</span> : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="section-heading">
          <h2>Recent Debug Artifacts</h2>
          <span>local files</span>
        </div>
        <div className="list">
          {runs.filter((run) => run.screenshot_path || run.html_snapshot_path).slice(0, 8).map((run) => (
            <article className="list-row" key={`artifact-${run.id}`}>
              <strong>{run.status}</strong>
              {run.screenshot_path ? <span>{run.screenshot_path}</span> : null}
              {run.html_snapshot_path ? <span>{run.html_snapshot_path}</span> : null}
            </article>
          ))}
          {!runs.some((run) => run.screenshot_path || run.html_snapshot_path) ? <p className="empty">No screenshots or HTML snapshots recorded yet.</p> : null}
        </div>
      </section>

      <section className="stack">
        <div className="section-heading">
          <h2>Recent Extracted Results</h2>
          <span>{results.length}</span>
        </div>
        <ResultTable results={results} />
      </section>
    </div>
  );
}
