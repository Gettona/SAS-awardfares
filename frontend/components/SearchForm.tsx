"use client";

import { useState } from "react";
import { Save, Search } from "lucide-react";

import { Destination, ExpandedRoute, AvailabilityResult, sendJson } from "@/lib/api";
import { ResultTable } from "./ResultTable";

type SearchResponse = {
  expanded_routes: ExpandedRoute[];
  results: AvailabilityResult[];
  companion_voucher_note?: string | null;
};

const origins = ["CPH", "ARN", "OSL"];
const regions = ["Caribbean", "Africa / Indian Ocean", "Asia"];

export function SearchForm({ destinations }: { destinations: Destination[] }) {
  const [response, setResponse] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    const form = new FormData(event.currentTarget);
    const payload = {
      name: String(form.get("name") || ""),
      origins: form.getAll("origins").map(String),
      destinations: form.getAll("destinations").map(String),
      regions: form.getAll("regions").map(String),
      start_date: String(form.get("start_date")),
      end_date: String(form.get("end_date")),
      cabin: String(form.get("cabin")),
      passengers: Number(form.get("passengers") || 1),
      min_seats: Number(form.get("min_seats") || 1),
      max_points: form.get("max_points") ? Number(form.get("max_points")) : null,
      trip_type: String(form.get("trip_type")),
      save: form.get("save") === "on"
    };

    try {
      const data = await sendJson<SearchResponse>("/search", "POST", payload);
      setResponse(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="stack">
      <form className="panel form-grid" onSubmit={onSubmit}>
        <label className="full">
          Saved search name
          <input name="name" placeholder="Winter business seats to the Caribbean" />
        </label>

        <fieldset>
          <legend>Origins</legend>
          <div className="choice-row">
            {origins.map((origin) => (
              <label key={origin} className="check">
                <input type="checkbox" name="origins" value={origin} defaultChecked />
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
                <input type="checkbox" name="regions" value={region} defaultChecked={region === "Caribbean"} />
                {region}
              </label>
            ))}
          </div>
        </fieldset>

        <label>
          Destination
          <select name="destinations" multiple size={5}>
            {destinations.map((destination) => (
              <option key={destination.airport_code} value={destination.airport_code}>
                {destination.name} ({destination.airport_code})
              </option>
            ))}
          </select>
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
          Start date
          <input name="start_date" type="date" defaultValue="2027-02-01" required />
        </label>

        <label>
          End date
          <input name="end_date" type="date" defaultValue="2027-03-31" required />
        </label>

        <label>
          Passengers
          <input name="passengers" type="number" min={1} defaultValue={2} />
        </label>

        <label>
          Minimum seats
          <input name="min_seats" type="number" min={1} defaultValue={2} />
        </label>

        <label>
          Max points
          <input name="max_points" type="number" min={0} step={1000} defaultValue={180000} />
        </label>

        <label>
          Trip type
          <select name="trip_type" defaultValue="return">
            <option value="one_way">One-way</option>
            <option value="return">Return</option>
          </select>
        </label>

        <label className="check full">
          <input name="save" type="checkbox" />
          Save this search
        </label>

        <div className="actions full">
          <button className="button primary" disabled={loading}>
            <Search size={16} aria-hidden />
            {loading ? "Searching" : "Search"}
          </button>
          <button className="button secondary" type="submit" name="saveQuick" onClick={(event) => {
            const form = event.currentTarget.form;
            const save = form?.elements.namedItem("save") as HTMLInputElement | null;
            if (save) save.checked = true;
          }}>
            <Save size={16} aria-hidden />
            Search and save
          </button>
        </div>
      </form>

      {error ? <p className="error">{error}</p> : null}

      {response ? (
        <section className="stack">
          {response.companion_voucher_note ? <p className="notice">{response.companion_voucher_note}</p> : null}
          <div className="panel">
            <div className="section-heading">
              <h2>Expanded Routes</h2>
              <span>{response.expanded_routes.length} candidates</span>
            </div>
            <div className="route-list">
              {response.expanded_routes.slice(0, 30).map((route) => (
                <span className="route-chip" key={`${route.origin}-${route.via_airport}-${route.destination}`}>
                  {route.airports.join(" -> ")}
                </span>
              ))}
            </div>
          </div>
          <ResultTable results={response.results} />
        </section>
      ) : null}
    </div>
  );
}
