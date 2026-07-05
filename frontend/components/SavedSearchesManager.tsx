"use client";

import { useState } from "react";
import { Plus, Save } from "lucide-react";

import { SavedSearch, sendJson } from "@/lib/api";

const origins = ["CPH", "ARN", "OSL"];
const regions = ["Caribbean", "Africa / Indian Ocean", "Asia"];

export function SavedSearchesManager({ initialSearches }: { initialSearches: SavedSearch[] }) {
  const [searches, setSearches] = useState(initialSearches);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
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
      passengers: Number(form.get("passengers") || 2),
      min_seats: Number(form.get("min_seats") || 2),
      max_points: form.get("max_points") ? Number(form.get("max_points")) : null,
      trip_type: String(form.get("trip_type")),
      save: true
    };
    try {
      const created = await sendJson<SavedSearch>("/saved-searches", "POST", payload);
      setSearches([created, ...searches]);
      event.currentTarget.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save search");
    }
  }

  return (
    <div className="stack two-column">
      <form className="panel form-grid compact" onSubmit={onSubmit}>
        <h2 className="form-title">
          <Plus size={18} aria-hidden />
          New Saved Search
        </h2>
        <label className="full">
          Name
          <input name="name" defaultValue="Any tropical destination under 180,000 EuroBonus points" required />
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
                <input name="regions" type="checkbox" value={region} defaultChecked={region === "Caribbean"} />
                {region}
              </label>
            ))}
          </div>
        </fieldset>
        <label>
          Destination codes
          <input name="destinations" placeholder="CUR, AUA, ZNZ" />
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
          <input name="start_date" type="date" defaultValue="2027-01-01" required />
        </label>
        <label>
          End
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
          <input name="max_points" type="number" step={1000} defaultValue={180000} />
        </label>
        <label>
          Trip type
          <select name="trip_type" defaultValue="return">
            <option value="one_way">One-way</option>
            <option value="return">Return</option>
          </select>
        </label>
        <button className="button primary full">
          <Save size={16} aria-hidden />
          Save
        </button>
        {error ? <p className="error full">{error}</p> : null}
      </form>

      <section className="panel">
        <div className="section-heading">
          <h2>Saved Searches</h2>
          <span>{searches.length}</span>
        </div>
        <div className="list">
          {searches.map((search) => (
            <article className="list-row" key={search.id}>
              <strong>{search.name ?? "Saved search"}</strong>
              <span>
                {search.origins.join(", ")}
                {" -> "}
                {search.destinations.length ? search.destinations.join(", ") : search.regions.join(", ")}
              </span>
              <span>
                {search.start_date} to {search.end_date} | {search.cabin} | min {search.min_seats} seats
              </span>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
