"use client";

import { useState } from "react";
import { Save } from "lucide-react";

import { sendJson } from "@/lib/api";

type Settings = {
  id: number;
  has_amex_2_for_1: boolean;
  has_sas_mastercard_fly_premium: boolean;
};

export function SettingsClient({ initialSettings }: { initialSettings: Settings }) {
  const [settings, setSettings] = useState(initialSettings);
  const [message, setMessage] = useState<string | null>(null);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const updated = await sendJson<Settings>("/settings", "PUT", {
      has_amex_2_for_1: form.get("has_amex_2_for_1") === "on",
      has_sas_mastercard_fly_premium: form.get("has_sas_mastercard_fly_premium") === "on"
    });
    setSettings(updated);
    setMessage("Settings saved.");
  }

  return (
    <form className="panel form-grid compact" onSubmit={onSubmit}>
      <label className="switch-row full">
        <span>
          <strong>Amex 2-for-1 voucher</strong>
          <small>Show estimated companion-voucher impact for two passengers.</small>
        </span>
        <input name="has_amex_2_for_1" type="checkbox" defaultChecked={settings.has_amex_2_for_1} />
      </label>
      <label className="switch-row full">
        <span>
          <strong>SAS Mastercard Fly Premium</strong>
          <small>Highlight SAS-operated flights where Fly Premium may matter.</small>
        </span>
        <input name="has_sas_mastercard_fly_premium" type="checkbox" defaultChecked={settings.has_sas_mastercard_fly_premium} />
      </label>
      <button className="button primary">
        <Save size={16} aria-hidden />
        Save settings
      </button>
      {message ? <span className="notice compact-notice">{message}</span> : null}
    </form>
  );
}
