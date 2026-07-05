import { getJson } from "@/lib/api";

type RouteRow = {
  id: number;
  origin: string;
  destination: string;
  destination_name: string;
  region: string;
  via_airport?: string | null;
  route_type: string;
  active: boolean;
};

export default async function RoutesPage() {
  const routes = await getJson<RouteRow[]>("/routes", []);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Routes</h1>
          <p>Seeded route expansion candidates through common SkyTeam hubs.</p>
        </div>
      </div>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Origin</th>
              <th>Via</th>
              <th>Destination</th>
              <th>Region</th>
              <th>Type</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {routes.map((route) => (
              <tr key={route.id}>
                <td data-label="Origin">{route.origin}</td>
                <td data-label="Via">{route.via_airport ?? "Direct"}</td>
                <td data-label="Destination">
                  {route.destination_name}
                  <span className="subtle">{route.destination}</span>
                </td>
                <td data-label="Region">{route.region}</td>
                <td data-label="Type">{route.route_type.replace("_", " ")}</td>
                <td data-label="Status">{route.active ? "Active" : "Inactive"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
