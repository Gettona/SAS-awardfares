import { SettingsClient } from "@/components/SettingsClient";
import { getJson } from "@/lib/api";

type Settings = {
  id: number;
  has_amex_2_for_1: boolean;
  has_sas_mastercard_fly_premium: boolean;
};

export default async function SettingsPage() {
  const settings = await getJson<Settings>("/settings", {
    id: 1,
    has_amex_2_for_1: false,
    has_sas_mastercard_fly_premium: false
  });

  return (
    <>
      <div className="page-title">
        <div>
          <h1>Settings</h1>
          <p>Personal assumptions for voucher and Fly Premium highlighting.</p>
        </div>
      </div>
      <SettingsClient initialSettings={settings} />
    </>
  );
}
