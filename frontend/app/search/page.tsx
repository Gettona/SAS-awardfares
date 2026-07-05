import { SearchForm } from "@/components/SearchForm";
import { Destination, getJson } from "@/lib/api";

export default async function SearchPage() {
  const destinations = await getJson<Destination[]>("/destinations", []);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Search</h1>
          <p>Run broad tropical award searches from Copenhagen, Stockholm, and Oslo.</p>
        </div>
      </div>
      <SearchForm destinations={destinations} />
    </>
  );
}
