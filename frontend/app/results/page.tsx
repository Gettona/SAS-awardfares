import { Search } from "lucide-react";

import { ResultTable } from "@/components/ResultTable";
import { AvailabilityResult, getJson, queryString } from "@/lib/api";

type Props = {
  searchParams: Promise<Record<string, string | undefined>>;
};

export default async function ResultsPage({ searchParams }: Props) {
  const params = await searchParams;
  const query = queryString(params);
  const results = await getJson<AvailabilityResult[]>(`/results${query}`, []);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Results</h1>
          <p>Availability with source, checked timestamp, freshness, confidence, and SAS confirmation reminders.</p>
        </div>
      </div>

      <form className="panel form-grid compact" action="/results">
        <label>
          Origin
          <select name="origin" defaultValue={params.origin ?? ""}>
            <option value="">Any</option>
            <option>CPH</option>
            <option>ARN</option>
            <option>OSL</option>
          </select>
        </label>
        <label>
          Destination
          <input name="destination" defaultValue={params.destination ?? ""} placeholder="CUR" maxLength={3} />
        </label>
        <label>
          Region
          <select name="region" defaultValue={params.region ?? ""}>
            <option value="">Any</option>
            <option>Caribbean</option>
            <option>Africa / Indian Ocean</option>
            <option>Asia</option>
          </select>
        </label>
        <label>
          Cabin
          <select name="cabin" defaultValue={params.cabin ?? ""}>
            <option value="">Any</option>
            <option value="economy">Economy</option>
            <option value="premium">Premium</option>
            <option value="business">Business</option>
          </select>
        </label>
        <label>
          Minimum seats
          <input name="min_seats" type="number" min={1} defaultValue={params.min_seats ?? ""} />
        </label>
        <label>
          Max points
          <input name="max_points" type="number" min={0} step={1000} defaultValue={params.max_points ?? ""} />
        </label>
        <label>
          Freshness
          <select name="freshness" defaultValue={params.freshness ?? ""}>
            <option value="">Any</option>
            <option>Live</option>
            <option>Fresh</option>
            <option>Recent</option>
            <option>Stale</option>
            <option>Very stale</option>
            <option>Estimated</option>
          </select>
        </label>
        <label>
          Confidence
          <select name="confidence" defaultValue={params.confidence ?? ""}>
            <option value="">Any</option>
            <option>High</option>
            <option>Medium</option>
            <option>Low</option>
            <option>Estimated</option>
          </select>
        </label>
        <label>
          Source
          <input name="source" defaultValue={params.source ?? ""} placeholder="Manual, MockProvider" />
        </label>
        <div className="actions full">
          <button className="button primary">
            <Search size={16} aria-hidden />
            Filter
          </button>
        </div>
      </form>

      <section className="stack" style={{ marginTop: 18 }}>
        <div className="section-heading">
          <h2>Availability Results</h2>
          <span>{results.length} results</span>
        </div>
        <ResultTable results={results} />
      </section>
    </>
  );
}
