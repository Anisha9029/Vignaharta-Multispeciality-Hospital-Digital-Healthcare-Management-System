import { useEffect, useState } from "react";
import { get, put } from "../../lib/api";
import { PageHeader, Spinner, useToast } from "../../components/ui";

interface Setting {
  value: string;
  group?: string;
}

export function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, Setting> | null>(null);
  const [dirty, setDirty] = useState<Record<string, string>>({});
  const toast = useToast();

  useEffect(() => {
    get<Record<string, Setting>>("/admin/settings").then(setSettings).catch(() => toast("Failed to load settings", "error"));
  }, []);

  const save = async () => {
    try {
      await put("/admin/settings", { settings: dirty });
      toast("Settings saved", "success");
      setDirty({});
      get<Record<string, Setting>>("/admin/settings").then(setSettings);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Save failed", "error");
    }
  };

  if (!settings) return <Spinner label="Loading settings…" />;

  const groups: Record<string, { key: string; value: string }[]> = {};
  for (const [key, s] of Object.entries(settings)) {
    const g = s.group ?? "general";
    (groups[g] ??= []).push({ key, value: dirty[key] ?? s.value });
  }

  return (
    <>
      <PageHeader
        title="System settings"
        sub="Branding, contact details and feature switches"
        actions={
          <button className="btn btn-primary" onClick={save} disabled={Object.keys(dirty).length === 0}>
            Save changes
          </button>
        }
      />

      <div className="grid cols-2">
        {Object.entries(groups).map(([group, entries]) => (
          <div className="card" key={group}>
            <h3>{group}</h3>
            {entries.map((e) => (
              <div className="field" key={e.key}>
                <label>{e.key}</label>
                <input
                  value={e.value}
                  onChange={(ev) => setDirty((d) => ({ ...d, [e.key]: ev.target.value }))}
                />
              </div>
            ))}
          </div>
        ))}
      </div>
    </>
  );
}
