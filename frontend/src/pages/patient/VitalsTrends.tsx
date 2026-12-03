import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { RefreshCw } from "lucide-react";
import { get } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatCard, useToast } from "../../components/ui";

interface Vital {
  recorded_at: string;
  temperature_c?: number | null;
  bp_systolic?: number | null;
  bp_diastolic?: number | null;
  heart_rate?: number | null;
  spo2?: number | null;
  bmi?: number | null;
  blood_sugar?: number | null;
  is_abnormal: boolean;
}

type MetricKey = "bp_systolic" | "bp_diastolic" | "heart_rate" | "spo2" | "temperature_c" | "bmi" | "blood_sugar";

const METRICS: { key: MetricKey; label: string; unit: string; color: string }[] = [
  { key: "bp_systolic", label: "Systolic BP", unit: "mmHg", color: "#0d9488" },
  { key: "bp_diastolic", label: "Diastolic BP", unit: "mmHg", color: "#2563eb" },
  { key: "heart_rate", label: "Heart rate", unit: "bpm", color: "#dc2626" },
  { key: "spo2", label: "Oxygen saturation", unit: "%", color: "#0891b2" },
  { key: "temperature_c", label: "Temperature", unit: "°C", color: "#d97706" },
  { key: "bmi", label: "BMI", unit: "kg/m²", color: "#7c3aed" },
  { key: "blood_sugar", label: "Blood sugar", unit: "mg/dL", color: "#65a30d" },
];

export function VitalsTrends() {
  const [vitals, setVitals] = useState<Vital[]>([]);
  const [metric, setMetric] = useState<MetricKey>("bp_systolic");
  const [range, setRange] = useState(90);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // The endpoint returns the newest 30 rows for the signed-in patient.
      setVitals(await get<Vital[]>("/patients/me/vitals"));
    } catch (err) {
      const message = err instanceof Error ? err.message : "Could not load your vitals";
      setError(message);
      toast(message, "error");
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = useMemo(() => {
    const cutoff = Date.now() - range * 24 * 60 * 60 * 1000;
    return vitals
      .filter((v) => range === 0 || new Date(v.recorded_at).getTime() >= cutoff)
      .map((v) => ({
        ...v,
        label: new Date(v.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
      }))
      .reverse(); // oldest → newest for a readable trend
  }, [vitals, range]);

  const selected = METRICS.find((m) => m.key === metric)!;
  const points = filtered
    .filter((v) => typeof v[metric] === "number")
    .map((v) => ({ label: v.label, value: Number(v[metric]), recorded_at: v.recorded_at }));
  const values = points.map((p) => p.value);
  const latest = values.length ? values[values.length - 1] : undefined;
  const first = values.length ? values[0] : undefined;
  const change = latest !== undefined && first !== undefined ? latest - first : null;
  const abnormal = filtered.filter((v) => v.is_abnormal).length;

  return (
    <>
      <PageHeader
        title="Vitals trends"
        sub="Your recorded measurements — real nurse-entered data only"
        actions={
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <select
              aria-label="Vital measurement"
              value={metric}
              onChange={(e) => setMetric(e.target.value as MetricKey)}
              style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}
            >
              {METRICS.map((m) => (
                <option key={m.key} value={m.key}>{m.label} ({m.unit})</option>
              ))}
            </select>
            <select
              aria-label="Date range"
              value={range}
              onChange={(e) => setRange(Number(e.target.value))}
              style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}
            >
              <option value={30}>Last 30 days</option>
              <option value={90}>Last 90 days</option>
              <option value={0}>All recorded</option>
            </select>
            <button className="btn btn-secondary" disabled={loading} onClick={() => void load()}>
              <RefreshCw size={16} aria-hidden /> Refresh
            </button>
          </div>
        }
      />

      {error && <div className="banner danger mb-4" role="alert">{error}</div>}

      {loading ? (
        <Spinner label="Loading your vitals…" />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No vitals in this range"
          body="Your nurse records vitals during visits. Once available, trends will appear here automatically."
        />
      ) : (
        <>
          <div className="grid cols-3 mb-4">
            <StatCard label={`Latest ${selected.label}`} value={latest !== undefined ? `${latest} ${selected.unit}` : "—"} />
            <StatCard
              label="Change from first"
              value={change === null ? "—" : `${change > 0 ? "+" : ""}${change.toFixed(1)} ${selected.unit}`}
              tone={change !== null && change < 0 ? "ok" : "info"}
            />
            <StatCard label="Abnormal readings" value={abnormal} tone={abnormal > 0 ? "warn" : "ok"} />
          </div>

          <div className="card">
            <h3>{selected.label} over time</h3>
            {points.length === 0 ? (
              <EmptyState title={`No ${selected.label} readings`} body="This measurement has not been recorded yet." />
            ) : (
              <div className="chart-box" style={{ height: 320 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={points} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
                    <Tooltip formatter={(value: number) => [`${value} ${selected.unit}`, selected.label]} />
                    <Line type="monotone" dataKey="value" stroke={selected.color} strokeWidth={2} dot={{ r: 3 }} name={selected.label} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
            <p className="small muted mt-3">
              Charts use only measurements stored for your account. A trend is information for you and your care team — it is not a diagnosis.
            </p>
          </div>
        </>
      )}
    </>
  );
}
