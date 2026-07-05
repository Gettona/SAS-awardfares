"use client";

import { useState } from "react";
import { Bell, Play, ToggleLeft, ToggleRight } from "lucide-react";

import { Alert, sendJson } from "@/lib/api";
import { Badge } from "./Badges";

const origins = ["CPH", "ARN", "OSL"];
const regions = ["Caribbean", "Africa / Indian Ocean", "Asia"];

export function AlertsManager({ initialAlerts }: { initialAlerts: Alert[] }) {
  const [alerts, setAlerts] = useState(initialAlerts);
  const [message, setMessage] = useState<string | null>(null);

  async function createAlert(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload = {
      name: String(form.get("name")),
      origins: form.getAll("origins").map(String),
      destinations: String(form.get("destinations") || "")
        .split(",")
        .map((item) => item.trim().toUpperCase())
        .filter(Boolean),
      regions: form.getAll("regions").map(String),
      start_date: String(form.get("start_date")),
      end_date: String(form.get("end_date")),
      cabin: String(form.get("cabin")),
      min_seats: Number(form.get("min_seats") || 2),
      max_points: form.get("max_points") ? Number(form.get("max_points")) : null,
      freshness_requirement: String(form.get("freshness_requirement")),
      active: form.get("active") === "on"
    };
    const created = await sendJson<Alert>("/alerts", "POST", payload);
    setAlerts([created, ...alerts]);
    event.currentTarget.reset();
  }

  async function toggle(alertId: number) {
    const updated = await sendJson<Alert>(`/alerts/${alertId}/toggle`, "PATCH");
    setAlerts(alerts.map((alert) => (alert.id === alertId ? updated : alert)));
  }

  async function runCheck() {
    const result = await sendJson<{ hits_created: number }>("/alerts/check", "POST");
    setMessage(`${result.hits_created} new alert hit${result.hits_created === 1 ? "" : "s"} created.`);
  }

  return (
    <div className="stack">
      <div className="actions">
        <button className="button primary" onClick={runCheck}>
          <Play size={16} aria-hidden />
          Run alert check
        </button>
        {message ? <span className="notice compact-notice">{message}</span> : null}
      </div>

      <div className="two-column">
        <form className="panel form-grid compact" onSubmit={createAlert}>
          <h2 className="form-title">
            <Bell size={18} aria-hidden />
            New Alert
          </h2>
          <label className="full">
            Name
            <input name="name" defaultValue="2 business seats to Zanzibar in February" required />
          </label>
          <fieldset>
            <legend>Origins</legend>
            <div className="choice-row">
              {origins.map((origin) => (
                <label key={origin} className="check">
                  <input name="origins" type="checkbox" value={origin} defaultChecked />
                  {origin}
                </label>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>Regions</legend>
            <div className="choice-row">
              {regions.map((region) => (
                <label key={region} className="check">
                  <input name="regions" type="checkbox" value={region} defaultChecked={region === "Africa / Indian Ocean"} />
                  {region}
                </label>
              ))}
            </div>
          </fieldset>
          <label>
            Destination codes
            <input name="destinations" defaultValue="ZNZ" />
          </label>
          <label>
            Cabin
            <select name="cabin" defaultValue="business">
              <option value="economy">Economy</option>
              <option value="premium">Premium</option>
              <option value="business">Business</option>
            </select>
          </label>
          <label>
            Start
            <input name="start_date" type="date" defaultValue="2027-02-01" required />
          </label>
          <label>
            End
            <input name="end_date" type="date" defaultValue="2027-02-28" required />
          </label>
          <label>
            Minimum seats
            <input name="min_seats" type="number" min={1} defaultValue={2} />
          </label>
          <label>
            Max points
            <input name="max_points" type="number" step={1000} defaultValue={180000} />
          </label>
          <label>
            Freshness
            <select name="freshness_requirement" defaultValue="Recent">
              <option>Live</option>
              <option>Fresh</option>
              <option>Recent</option>
              <option>Stale</option>
              <option>Very stale</option>
              <option>Estimated</option>
            </select>
          </label>
          <label className="check">
            <input name="active" type="checkbox" defaultChecked />
            Active
          </label>
          <button className="button primary full">
            <Bell size={16} aria-hidden />
            Create alert
          </button>
        </form>

        <section className="panel">
          <div className="section-heading">
            <h2>Active Alerts</h2>
            <span>{alerts.filter((alert) => alert.active).length} active</span>
          </div>
          <div className="list">
            {alerts.map((alert) => (
              <article className="list-row split" key={alert.id}>
                <div>
                  <strong>{alert.name}</strong>
                  <span>
                    {alert.origins.join(", ")}
                    {" -> "}
                    {alert.destinations.length ? alert.destinations.join(", ") : alert.regions.join(", ")}
                  </span>
                  <span>
                    {alert.start_date} to {alert.end_date} | {alert.cabin} | min {alert.min_seats} seats | {alert.hit_count} hits
                  </span>
                </div>
                <button className="icon-button" onClick={() => toggle(alert.id)} aria-label="Toggle alert">
                  {alert.active ? <ToggleRight size={22} aria-hidden /> : <ToggleLeft size={22} aria-hidden />}
                </button>
                <Badge tone={alert.active ? "green" : "neutral"}>{alert.active ? "Active" : "Inactive"}</Badge>
              </article>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
