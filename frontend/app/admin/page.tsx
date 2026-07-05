import { Badge } from "@/components/Badges";
import { AdminStatus, getJson } from "@/lib/api";
import Link from "next/link";

const emptyAdmin: AdminStatus = {
  number_of_searches: 0,
  number_of_availability_results: 0,
  active_alerts: 0,
  alert_hits_sent: 0,
  provider_status: [],
  stale_routes: [],
  failed_jobs: [],
  recent_errors: []
};

export default async function AdminPage() {
  const admin = await getJson<AdminStatus>("/admin", emptyAdmin);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Admin</h1>
          <p>Provider runs, stale routes, failed jobs, and recent errors.</p>
        </div>
      </div>

      <section className="metrics">
        <div className="metric">
          <strong>{admin.number_of_searches}</strong>
          <span>Searches</span>
        </div>
        <div className="metric">
          <strong>{admin.number_of_availability_results}</strong>
          <span>Results</span>
        </div>
        <div className="metric">
          <strong>{admin.active_alerts}</strong>
          <span>Active alerts</span>
        </div>
        <div className="metric">
          <strong>{admin.alert_hits_sent}</strong>
          <span>Alert hits sent</span>
        </div>
      </section>

      <div className="two-column">
        <section className="panel">
          <div className="section-heading">
            <h2>Providers</h2>
            <span>{admin.provider_status.length}</span>
          </div>
          <div className="list">
            {admin.provider_status.map((provider) => (
              <article className="list-row" key={provider.provider_name}>
                <strong>{provider.provider_name}</strong>
                <span>{provider.mode}</span>
                <Badge tone={provider.status === "ready" ? "green" : "neutral"}>{provider.status}</Badge>
              </article>
            ))}
          </div>
          <div className="actions" style={{ marginTop: 14 }}>
            <Link className="button secondary" href="/admin/providers/browser">
              Browser provider
            </Link>
          </div>
        </section>

        <section className="panel">
          <div className="section-heading">
            <h2>Stale Routes</h2>
            <span>{admin.stale_routes.length}</span>
          </div>
          <div className="route-list">
            {admin.stale_routes.map((route) => (
              <span className="route-chip" key={route}>
                {route}
              </span>
            ))}
          </div>
        </section>
      </div>

      <section className="panel" style={{ marginTop: 18 }}>
        <div className="section-heading">
          <h2>Failed Jobs</h2>
          <span>{admin.failed_jobs.length}</span>
        </div>
        {admin.failed_jobs.length ? (
          <pre>{JSON.stringify(admin.failed_jobs, null, 2)}</pre>
        ) : (
          <p className="empty">No failed jobs recorded.</p>
        )}
      </section>
    </>
  );
}
