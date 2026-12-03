import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { get, post } from "../../lib/api";
import { EmptyState, Field, PageHeader, useToast } from "../../components/ui";

interface Assignment { patient_id: number; name?: string; patient_ref: string }
interface Vital {
  recorded_at: string; recorded_by?: number;
  temperature_c?: number; bp_systolic?: number; bp_diastolic?: number;
  heart_rate?: number; spo2?: number; respiratory_rate?: number;
  weight_kg?: number; height_cm?: number; bmi?: number;
  blood_sugar?: number; pain_level?: number; is_abnormal: boolean;
}

const EMPTY = {
  temperature_c: "", bp_systolic: "", bp_diastolic: "",
  heart_rate: "", spo2: "", respiratory_rate: "",
  weight_kg: "", height_cm: "", blood_sugar: "", pain_level: "",
};

export function RecordVitals() {
  const [patients, setPatients] = useState<Assignment[]>([]);
  const [patientId, setPatientId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY });
  const [abnormalReasons, setAbnormalReasons] = useState<string[]>([]);
  const [vitals, setVitals] = useState<Vital[]>([]);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const loadPatients = async () => {
    try {
      const rows = await get<Assignment[]>("/nurse/assignments");
      setPatients(rows);
      const preset = searchParams.get("patient");
      if (preset) {
        const match = rows.find((p) => String(p.patient_id) === preset);
        if (match) setPatientId(match.patient_id);
        else if (rows[0]) setPatientId(rows[0].patient_id);
      } else if (rows[0]) {
        setPatientId(rows[0].patient_id);
      }
    } catch {
      toast("Could not load assigned patients", "error");
    }
  };

  const loadVitals = async (pid: number) => {
    try {
      const v = await get<Vital[]>(`/nurse/patients/${pid}/vitals`);
      setVitals(v);
    } catch { setVitals([]); }
  };

  useEffect(() => {
    loadPatients();
  }, []);

  useEffect(() => {
    if (patientId) loadVitals(patientId);
  }, [patientId]);

  const set = (k: keyof typeof EMPTY) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (confirmAbnormal: boolean) => {
    if (!patientId) return;
    setBusy(true);
    const body: Record<string, unknown> = { patient_id: patientId, confirm_abnormal: confirmAbnormal };
    for (const [k, v] of Object.entries(form)) {
      if (v !== "") body[k] = Number(v);
    }
    try {
      await post("/nurse/vitals", body);
      toast("Vitals recorded", "success");
      setForm({ ...EMPTY });
      if (patientId) loadVitals(patientId);
    } catch (err) {
      if (err instanceof Error && err.message.includes("abnormal")) {
        const reasons = (err as { data?: { error?: { reasons?: string[] } } }).data?.error?.reasons ?? [];
        setAbnormalReasons(reasons.length ? reasons : ["Please review flagged values."]);
        toast("Abnormal values — confirm to save", "error");
      } else {
        toast(err instanceof Error ? err.message : "Save failed", "error");
      }
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <PageHeader title="Record vitals" sub="Entry with automatic abnormal-value flags" />
      <div className="card" style={{ maxWidth: 720 }}>
        <Field label="Patient">
          <select value={patientId ?? ""} onChange={(e) => {
            const v = Number(e.target.value);
            setPatientId(v || null);
            loadVitals(v || 0);
          }}>
            {patients.length === 0 && <option value="">No assigned patients</option>}
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                {p.name} ({p.patient_ref})
              </option>
            ))}
          </select>
        </Field>
        <div className="grid cols-3">
          <Field label="Temperature °C">
            <input type="number" step="0.1" value={form.temperature_c} onChange={set("temperature_c")} placeholder="36.6" />
          </Field>
          <Field label="BP systolic">
            <input type="number" value={form.bp_systolic} onChange={set("bp_systolic")} placeholder="120" />
          </Field>
          <Field label="BP diastolic">
            <input type="number" value={form.bp_diastolic} onChange={set("bp_diastolic")} placeholder="80" />
          </Field>
          <Field label="Heart rate">
            <input type="number" value={form.heart_rate} onChange={set("heart_rate")} placeholder="72" />
          </Field>
          <Field label="SpO₂ %">
            <input type="number" value={form.spo2} onChange={set("spo2")} placeholder="98" />
          </Field>
          <Field label="Respiratory rate">
            <input type="number" value={form.respiratory_rate} onChange={set("respiratory_rate")} placeholder="16" />
          </Field>
          <Field label="Weight kg">
            <input type="number" step="0.1" value={form.weight_kg} onChange={set("weight_kg")} />
          </Field>
          <Field label="Height cm">
            <input type="number" value={form.height_cm} onChange={set("height_cm")} />
          </Field>
          <Field label="Blood sugar">
            <input type="number" value={form.blood_sugar} onChange={set("blood_sugar")} placeholder="95" />
          </Field>
          <Field label="Pain level (0-10)">
            <input type="number" min={0} max={10} value={form.pain_level} onChange={set("pain_level")} />
          </Field>
        </div>

        {abnormalReasons.length > 0 && (
          <div className="card mb-4" style={{ background: "var(--danger-soft)", borderColor: "var(--danger)" }}>
            <strong>Abnormal values flagged — review before saving.</strong>
            <ul className="small">
              {abnormalReasons.map((r, i) => <li key={i}>{r}</li>)}
            </ul>
          </div>
        )}

        <div className="row">
          <button className="btn btn-primary" disabled={!patientId || busy} onClick={() => submit(false)}>
            {busy ? "Saving…" : "Save vitals"}
          </button>
          <button className="btn btn-danger" disabled={!patientId || busy} onClick={() => submit(true)}>
            Confirm abnormal & save
          </button>
        </div>
      </div>

      <div className="card mt-4" style={{ maxWidth: 720 }}>
        <div className="card-header">
          <h2 style={{ margin: 0 }}>Vitals history</h2>
        </div>
        {vitals.length === 0 ? (
          <EmptyState title="No vitals recorded yet" body="Saved readings appear here in chronological order." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>When</th><th>Temp °C</th><th>BP</th><th>HR</th><th>SpO₂</th><th>Sugar</th><th>Flag</th>
                </tr>
              </thead>
              <tbody>
                {[...vitals].reverse().map((v, i) => (
                  <tr key={i}>
                    <td className="nowrap">{new Date(v.recorded_at).toLocaleString()}</td>
                    <td>{v.temperature_c ?? "—"}</td>
                    <td>{v.bp_systolic ? `${v.bp_systolic}/${v.bp_diastolic}` : "—"}</td>
                    <td>{v.heart_rate ?? "—"}</td>
                    <td>{v.spo2 ?? "—"}</td>
                    <td>{v.blood_sugar ?? "—"}</td>
                    <td>{v.is_abnormal ? <span className="badge high">Abnormal</span> : <span className="badge low">Normal</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}