import { ManualImportForm } from "@/components/ManualImportForm";

export default function ManualImportPage() {
  return (
    <>
      <div className="page-title">
        <div>
          <h1>Manual Import</h1>
          <p>Add availability found from manual checks or external award tools, clearly labeled by source.</p>
        </div>
      </div>
      <ManualImportForm />
    </>
  );
}
