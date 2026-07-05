import { AlertsManager } from "@/components/AlertsManager";
import { Alert, getJson } from "@/lib/api";

export default async function AlertsPage() {
  const alerts = await getJson<Alert[]>("/alerts", []);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Alerts</h1>
          <p>Mock email alerts for matching fresh award availability.</p>
        </div>
      </div>
      <AlertsManager initialAlerts={alerts} />
    </>
  );
}
