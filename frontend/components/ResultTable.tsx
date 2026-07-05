import { AvailabilityResult, formatMoney, formatPoints } from "@/lib/api";
import { ConfidenceBadge, EuroBonusStatusBadge, FreshnessBadge, ValueBadge } from "./Badges";

export function ResultTable({ results }: { results: AvailabilityResult[] }) {
  if (!results.length) {
    return <p className="empty">No matching availability yet. Manual imports and mock provider runs will appear here.</p>;
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Route</th>
            <th>Date</th>
            <th>Cabin</th>
            <th>Seats</th>
            <th>Price</th>
            <th>Airline</th>
            <th>Source</th>
            <th>EuroBonus</th>
            <th>Freshness</th>
            <th>Confidence</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody>
          {results.map((result) => (
            <tr key={result.id}>
              <td data-label="Route">
                <strong>
                  {result.origin}
                  {" -> "}
                  {result.destination}
                </strong>
                <span className="subtle">{result.segments.map((segment) => `${segment.origin}-${segment.destination}`).join(" / ")}</span>
              </td>
              <td data-label="Date">
                {result.departure_date}
                {result.return_date ? <span className="subtle">Return {result.return_date}</span> : null}
              </td>
              <td data-label="Cabin" className="capitalize">
                {result.cabin}
              </td>
              <td data-label="Seats">{result.seats ?? "Unknown"}</td>
              <td data-label="Price">
                {formatPoints(result.points)}
                <span className="subtle">{formatMoney(result.taxes)}</span>
                <ValueBadge value={result.value_label} />
              </td>
              <td data-label="Airline">
                {result.airline ?? "Unknown"}
                {result.flight_numbers ? <span className="subtle">{result.flight_numbers}</span> : null}
              </td>
              <td data-label="Source">
                {result.source}
                <span className="subtle">Checked {new Date(result.checked_at).toLocaleString()}</span>
              </td>
              <td data-label="EuroBonus">
                <EuroBonusStatusBadge value={result.eurobonus_status} />
              </td>
              <td data-label="Freshness">
                <FreshnessBadge value={result.freshness} />
              </td>
              <td data-label="Confidence">
                <ConfidenceBadge value={result.confidence} />
              </td>
              <td data-label="Notes">
                {result.mixed_cabin ? <span className="warning">Mixed cabin</span> : <span className="subtle">Single cabin</span>}
                {result.confirm_on_sas_reminder ? <span className="subtle">{result.confirm_on_sas_reminder}</span> : null}
                {result.notes ? <span className="subtle">{result.notes}</span> : null}
                {result.fly_premium_hint ? <span className="subtle">{result.fly_premium_hint}</span> : null}
                {result.companion_voucher_note ? <span className="subtle">{result.companion_voucher_note}</span> : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
