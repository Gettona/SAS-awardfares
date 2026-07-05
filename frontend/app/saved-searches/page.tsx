import { SavedSearchesManager } from "@/components/SavedSearchesManager";
import { SavedSearch, getJson } from "@/lib/api";

export default async function SavedSearchesPage() {
  const searches = await getJson<SavedSearch[]>("/saved-searches", []);

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Saved Searches</h1>
          <p>Reusable searches for winter, region, cabin, and points windows.</p>
        </div>
      </div>
      <SavedSearchesManager initialSearches={searches} />
    </>
  );
}
