import { Search } from "lucide-react";

import { EuroBonusStatusBadge } from "@/components/Badges";
import { getJson, queryString } from "@/lib/api";

type CalendarCabin = null | {
  seats: number | null;
  freshness: string;
  confidence: string;
  points?: number | null;
  source: string;
  checked_at: string;
  eurobonus_status: "confirmed" | "likely" | "partner_signal_only" | "unknown" | "not_bookable";
  confirm_on_sas_reminder: boolean;
};

type CalendarDay = {
  date: string;
  economy: CalendarCabin;
  premium: CalendarCabin;
  business: CalendarCabin;
};

type CalendarResponse = {
  month: string;
  days: CalendarDay[];
};

type Props = {
  searchParams: Promise<Record<string, string | undefined>>;
};

function cabinCell(value: CalendarCabin) {
  if (!value) return <span className="subtle">-</span>;
  return (
    <span>
      {value.seats ?? "Unknown"} seats
      <span className="subtle">{value.freshness} / {value.confidence}</span>
      <span className="subtle">{value.source} | checked {new Date(value.checked_at).toLocaleString()}</span>
      <EuroBonusStatusBadge value={value.eurobonus_status} />
      {value.confirm_on_sas_reminder ? <span className="subtle">Confirm on SAS before booking</span> : null}
    </span>
  );
}

export default async function CalendarPage({ searchParams }: Props) {
  const params = await searchParams;
  const month = params.month ?? "2027-02";
  const query = queryString({ month, origin: params.origin, destination: params.destination });
  const calendar = await getJson<CalendarResponse>(`/calendar${query}`, { month, days: [] });

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Calendar</h1>
          <p>Month view for route or destination availability by cabin.</p>
        </div>
      </div>

      <form className="panel form-grid compact" action="/calendar">
        <label>
          Month
          <input name="month" type="month" defaultValue={month} />
        </label>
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
        <button className="button primary">
          <Search size={16} aria-hidden />
          View
        </button>
      </form>

      <section className="table-wrap" style={{ marginTop: 18 }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Economy</th>
              <th>Premium</th>
              <th>Business</th>
            </tr>
          </thead>
          <tbody>
            {calendar.days.map((day) => (
              <tr key={day.date}>
                <td data-label="Date">{day.date}</td>
                <td data-label="Economy">{cabinCell(day.economy)}</td>
                <td data-label="Premium">{cabinCell(day.premium)}</td>
                <td data-label="Business">{cabinCell(day.business)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
