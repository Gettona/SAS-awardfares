import { Badge } from "@/components/Badges";
import { ResultTable } from "@/components/ResultTable";
import { Dashboard, getJson } from "@/lib/api";

const emptyDashboard: Dashboard = {
  best_current_finds: [],
  new_availability: [],
  saved_searches: [],
  active_alerts: [],
  routes_checked_recently: [],
  stale_routes: [],
  provider_status: [],
  counts: { searches: 0, availability_results: 0, active_alerts: 0, alert_hits: 0 }
};

export default async function DashboardPage() {
  const dashboard = await getJson<Dashboard>("/dashboard", emptyDashboard);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Dashboard</h1>
          <p>Best finds, active alerts, stale routes, and provider health in one place.</p>
        </div>
      </div>

      <section className="metrics">
        <div className="metric">
          <strong>{dashboard.counts.availability_results}</strong>
          <span>Availability results</span>
        </div>
        <div className="metric">
          <strong>{dashboard.counts.searches}</strong>
          <span>Saved searches</span>
        </div>
        <div className="metric">
          <strong>{dashboard.counts.active_alerts}</strong>
          <span>Active alerts</span>
        </div>
        <div className="metric">
          <strong>{dashboard.counts.alert_hits}</strong>
          <span>Alert hits sent</span>
        </div>
      </section>

      <div className="stack">
        <section>
          <div className="section-heading">
            <h2>Best Current Finds</h2>
            <span>{dashboard.best_current_finds.length} results</span>
          </div>
          <ResultTable results={dashboard.best_current_finds} />
        </section>

        <div className="two-column">
          <section className="panel">
            <div className="section-heading">
              <h2>Saved Searches</h2>
              <span>{dashboard.saved_searches.length}</span>
            </div>
            <div className="list">
              {dashboard.saved_searches.map((search) => (
                <article className="list-row" key={search.id}>
                  <strong>{search.name ?? "Saved search"}</strong>
                  <span>
                    {search.origins.join(", ")}
                    {" -> "}
                    {search.destinations.length ? search.destinations.join(", ") : search.regions.join(", ")}
                  </span>
                  <span>
                    {search.start_date} to {search.end_date} | {search.cabin}
                  </span>
                </article>
              ))}
            </div>
          </section>

          <section className="panel">
            <div className="section-heading">
              <h2>Provider Status</h2>
              <span>{dashboard.provider_status.length}</span>
            </div>
            <div className="provider-grid">
              {dashboard.provider_status.map((provider) => (
                <article className="list-row" key={provider.provider_name}>
                  <strong>{provider.provider_name}</strong>
                  <span>{provider.mode}</span>
                  <Badge tone={provider.status === "ready" ? "green" : "neutral"}>{provider.status}</Badge>
                </article>
              ))}
            </div>
          </section>
        </div>

        <div className="two-column">
          <section className="panel">
            <div className="section-heading">
              <h2>Routes Checked Recently</h2>
              <span>{dashboard.routes_checked_recently.length}</span>
            </div>
            <div className="route-list">
              {dashboard.routes_checked_recently.map((route) => (
                <span className="route-chip" key={route}>
                  {route}
                </span>
              ))}
            </div>
          </section>

          <section className="panel">
            <div className="section-heading">
              <h2>Stale Routes</h2>
              <span>{dashboard.stale_routes.length}</span>
            </div>
            <div className="route-list">
              {dashboard.stale_routes.map((route) => (
                <span className="route-chip" key={route}>
                  {route}
                </span>
              ))}
            </div>
          </section>
        </div>
      </div>
    </>
  );
}
