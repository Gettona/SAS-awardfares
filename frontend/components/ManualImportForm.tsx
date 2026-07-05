"use client";

import { useState } from "react";
import { PlusCircle } from "lucide-react";

import { AvailabilityResult, sendJson } from "@/lib/api";
import { ResultTable } from "./ResultTable";

export function ManualImportForm() {
  const [result, setResult] = useState<AvailabilityResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const form = new FormData(event.currentTarget);
    const checkedAt = String(form.get("checked_at"));
    const payload = {
      origin: String(form.get("origin")),
      destination: String(form.get("destination")),
      departure_date: String(form.get("departure_date")),
      return_date: form.get("return_date") ? String(form.get("return_date")) : null,
      cabin: String(form.get("cabin")),
      seats: Number(form.get("seats") || 1),
      airline: String(form.get("airline") || ""),
      flight_numbers: String(form.get("flight_numbers") || ""),
      points: form.get("points") ? Number(form.get("points")) : null,
      taxes: form.get("taxes") ? Number(form.get("taxes")) : null,
      source: String(form.get("source") || "Manual"),
      checked_at: new Date(checkedAt).toISOString(),
      confidence: String(form.get("confidence")),
      eurobonus_status: String(form.get("eurobonus_status") || "unknown"),
      mixed_cabin: form.get("mixed_cabin") === "on",
      notes: String(form.get("notes") || "")
    };
    try {
      const created = await sendJson<AvailabilityResult>("/manual-import", "POST", payload);
      setResult(created);
      event.currentTarget.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    }
  }

  const nowLocal = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  return (
    <div className="stack">
      <form className="panel form-grid" onSubmit={onSubmit}>
        <label>
          Origin
          <input name="origin" defaultValue="CPH" maxLength={3} required />
        </label>
        <label>
          Destination
          <input name="destination" defaultValue="CUR" maxLength={3} required />
        </label>
        <label>
          Departure date
          <input name="departure_date" type="date" defaultValue="2027-02-12" required />
        </label>
        <label>
          Return date
          <input name="return_date" type="date" defaultValue="2027-02-26" />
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
          Seats
          <input name="seats" type="number" min={1} defaultValue={2} />
        </label>
        <label>
          Airline
          <input name="airline" defaultValue="KLM" />
        </label>
        <label>
          Flight numbers
          <input name="flight_numbers" placeholder="KL1270, KL735" />
        </label>
        <label>
          Points
          <input name="points" type="number" step={1000} defaultValue={176000} />
        </label>
        <label>
          Taxes
          <input name="taxes" type="number" step={1} defaultValue={1280} />
        </label>
        <label>
          Source
          <select name="source" defaultValue="Manual">
            <option>Manual</option>
            <option>SAS EuroBonus</option>
            <option>Flying Blue</option>
            <option>KLM</option>
            <option>Air France</option>
            <option>Delta</option>
            <option>Bonussok</option>
            <option>AwardFares</option>
            <option>Seats.aero</option>
            <option>Estimated cache</option>
          </select>
        </label>
        <label>
          Checked at
          <input name="checked_at" type="datetime-local" defaultValue={nowLocal} required />
        </label>
        <label>
          Confidence
          <select name="confidence" defaultValue="Medium">
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
            <option>Estimated</option>
          </select>
        </label>
        <label>
          EuroBonus status
          <select name="eurobonus_status" defaultValue="unknown">
            <option value="confirmed">Confirmed</option>
            <option value="likely">Likely</option>
            <option value="partner_signal_only">Partner signal only</option>
            <option value="unknown">Unknown</option>
            <option value="not_bookable">Not bookable</option>
          </select>
        </label>
        <label className="check">
          <input name="mixed_cabin" type="checkbox" />
          Mixed cabin
        </label>
        <label className="full">
          Notes
          <textarea name="notes" rows={4} placeholder="Where you saw it, caveats, or booking notes" />
        </label>
        <button className="button primary full">
          <PlusCircle size={16} aria-hidden />
          Add availability
        </button>
      </form>
      {error ? <p className="error">{error}</p> : null}
      {result ? (
        <section className="stack">
          <h2>Imported Result</h2>
          <ResultTable results={[result]} />
        </section>
      ) : null}
    </div>
  );
}
