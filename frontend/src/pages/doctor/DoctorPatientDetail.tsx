import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ClipboardList,
  FileDown,
  FileText,
  HeartPulse,
  RefreshCw,
} from "lucide-react";
import { download, get } from "../../lib/api";
import {
  EmptyState,
  Field,
  PageHeader,
  SectionTitle,
  Spinner,
  StatCard,
  StatusBadge,
  useToast,
} from "../../components/ui";

interface HistoryPayload {
  patient: {
    id: number;
    patient_id?: string | null;
    name?: string | null;
    blood_group?: string | null;
    allergies?: string | null;
    chronic_conditions?: string | null;
  };
  consultations: {
    consultation_id: number;
    appointment_id: string;
    status: string;
    symptoms?: string | null;
    symptom_duration?: string | null;
    observations?: string | null;
    diagnosis?: string | null;
    advice?: string | null;
    doctor_notes?: string | null;
    follow_up_date?: string | null;
    prescription_id?: string | null;
    amended_at?: string | null;
    amendment_reason?: string | null;
    created_at: string;
    diagnoses: string[];
  }[];
  prescriptions: {
    prescription_id: string;
    status: string;
    created_at: string;
    items: { medicine: string; dosage?: string; frequency?: string; duration_days?: number; quantity: number }[];
  }[];
  diagnoses: { name: string; notes?: string | null; diagnosed_on: string }[];
  reports: { report_id: string; title: string; report_type?: string; report_date: string; download_url: string; original_filename?: string }[];
  care_records: {
    id: number;
    care_details: string;
    notes?: string | null;
    status: string;
    nurse_name?: string | null;
    created_at: string;
    completed_at?: string | null;
  }[];
  nursing_notes: { id: number; note: string; nurse_name?: string | null; created_at: string }[];
  care_summary: { pending: number; completed: number };
}

interface VitalReading {
  id: number;
  recorded_at: string;
  temperature_c?: number | null;
  bp_systolic?: number | null;
  bp_diastolic?: number | null;
  heart_rate?: number | null;
  spo2?: number | null;
  respiratory_rate?: number | null;
  weight_kg?: number | null;
  bmi?: number | null;
  blood_sugar?: number | null;
  pain_level?: number | null;
  observations?: string | null;
  care_notes?: string | null;
  is_abnormal: boolean;
  abnormal_reasons?: string | null;
  nurse_name?: string | null;
  edited_at?: string | null;
}

interface VitalsResponse {
  count: number;
  abnormal_count: number;
  readings: VitalReading[];
}

type MetricKey = "bp_systolic" | "bp_diastolic" | "heart_rate" | "spo2" | "temperature_c" | "blood_sugar";

const METRICS: { key: MetricKey; label: string; unit: string; color: string }[] = [
  { key: "bp_systolic", label: "Systolic BP", unit: "mmHg", color: "#0d9488" },
  { key: "bp_diastolic", label: "Diastolic BP", unit: "mmHg", color: "#2563eb" },
  { key: "heart_rate", label: "Heart rate", unit: "bpm", color: "#dc2626" },
  { key: "spo2", label: "SpO₂", unit: "%", color: "#0891b2" },
  { key: "temperature_c", label: "Temperature", unit: "°C", color: "#d97706" },
  { key: "blood_sugar", label: "Blood sugar", unit: "mg/dL", color: "#65a30d" },
];

export function DoctorPatientDetail() {
  const { patientId } = useParams();
  const id = Number(patientId);
  const [history, setHistory] = useState<HistoryPayload | null>(null);
  const [vitals, setVitals] = useState<VitalsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [vitalsLoading, setVitalsLoading] = useState(false);
  const [metric, setMetric] = useState<MetricKey>("bp_systolic");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [abnormalOnly, setAbnormalOnly] = useState(false);
  const [downloading, setDownloading] = useState<string | null>(null);
  const toast = useToast();

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      setHistory(await get<HistoryPayload>(`/doctors/patients/${id}/history`));
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load this patient", "error");
    } finally {
      setLoading(false);
    }
  }, [id, toast]);

  const loadVitals = useCallback(async () => {
    setVitalsLoading(true);
    try {
      const params = new URLSearchParams();
      if (fromDate) params.set("from_date", fromDate);
      if (toDate) params.set("to_date", toDate);
      if (abnormalOnly) params.set("abnormal_only", "true");
      const qs = params.toString();
      setVitals(await get<VitalsResponse>(`/doctors/patients/${id}/vitals${qs ? `?${qs}` : ""}`));
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load vitals", "error");
    } finally {
      setVitalsLoading(false);
    }
  }, [id, fromDate, toDate, abnormalOnly, toast]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    void loadVitals();
  }, [loadVitals]);

  const save = async (key: string, path: string, filename: string) => {
    setDownloading(key);
    try {
      await download(path, filename);
      toast("Download started", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "error");
    } finally {
      setDownloading(null);
    }
  };

  const readings = vitals?.readings ?? [];
  const selected = METRICS.find((m) => m.key === metric)!;
  const points = useMemo(
    () =>
      [...readings]
        .filter((r) => typeof r[metric] === "number")
        .reverse()
        .map((r) => ({
          label: new Date(r.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
          value: Number(r[metric]),
        })),
    [readings, metric],
  );

  const latest = readings[0];
  const nurseCount = new Set(readings.map((r) => r.nurse_name).filter(Boolean)).size;

  if (loading) return <Spinner label="Loading patient…" />;

  if (!history) {
    return (
      <EmptyState
        title="Patient not available"
        body="This patient is not linked to your care, or may have been removed."
      />
    );
  }

  const p = history.patient;

  return (
    <div className="page-enter">
      <PageHeader
        breadcrumb={
          <Link to="/doctor/patients" className="small row" style={{ gap: 6, marginBottom: 8 }}>
            <ArrowLeft size={14} aria-hidden /> Back to my patients
          </Link>
        }
        title={p.name ?? "Patient"}
        sub={`${p.patient_id ?? ""} · Blood ${p.blood_group ?? "—"} · Allergies ${p.allergies ?? "none"} · Chronic ${p.chronic_conditions ?? "none"}`}
        actions={
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <button
              className="btn btn-secondary sm"
              disabled={downloading !== null}
              onClick={() => void save("vitals", `/doctors/patients/${id}/vitals/pdf`, `vitals-${id}.pdf`)}
            >
              <FileDown size={14} aria-hidden /> Vitals PDF
            </button>
            <button
              className="btn btn-secondary sm"
              disabled={downloading !== null}
              onClick={() => void save("history", `/doctors/patients/${id}/history/pdf`, `medical-history-${id}.pdf`)}
            >
              <FileDown size={14} aria-hidden /> Full history PDF
            </button>
          </div>
        }
      />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard
          label="Latest vitals"
          value={latest ? new Date(latest.recorded_at).toLocaleDateString() : "—"}
          icon={HeartPulse}
          tone={latest?.is_abnormal ? "danger" : "ok"}
        />
        <StatCard
          label="Abnormal readings"
          value={vitals?.abnormal_count ?? 0}
          icon={AlertTriangle}
          tone={(vitals?.abnormal_count ?? 0) > 0 ? "warn" : "ok"}
        />
        <StatCard label="Nurses reporting" value={nurseCount} icon={Activity} />
        <StatCard
          label="Nursing care"
          value={`${history.care_summary.completed} done / ${history.care_summary.pending} pending`}
          icon={ClipboardList}
          tone={history.care_summary.pending > 0 ? "warn" : "ok"}
        />
      </div>

      <div className="card mb-4">
        <SectionTitle
          action={
            <button className="btn btn-secondary sm" onClick={() => void loadVitals()} disabled={vitalsLoading}>
              <RefreshCw size={14} aria-hidden /> Refresh
            </button>
          }
        >
          Vital monitoring
        </SectionTitle>
        <div className="grid cols-4" style={{ gap: 12 }}>
          <Field label="From">
            <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
          </Field>
          <Field label="To">
            <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
          </Field>
          <Field label="Metric">
            <select value={metric} onChange={(e) => setMetric(e.target.value as MetricKey)}>
              {METRICS.map((m) => (
                <option key={m.key} value={m.key}>{m.label} ({m.unit})</option>
              ))}
            </select>
          </Field>
          <Field label="Filter">
            <label className="row" style={{ gap: 8, alignItems: "center", minHeight: 36 }}>
              <input type="checkbox" checked={abnormalOnly} onChange={(e) => setAbnormalOnly(e.target.checked)} />
              <span className="small">Abnormal only</span>
            </label>
          </Field>
        </div>

        {vitalsLoading ? (
          <Spinner label="Loading vitals…" />
        ) : points.length === 0 ? (
          <EmptyState title="No readings for this metric" body="Try another metric or widen the date range." />
        ) : (
          <div className="chart-box" style={{ height: 300 }}>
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
      </div>

      <div className="card mb-4">
        <SectionTitle>Vitals history ({vitals?.count ?? 0})</SectionTitle>
        {readings.length === 0 ? (
          <EmptyState title="No vitals recorded" body="Nursing staff record vitals during care." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Nurse</th>
                  <th>Temp</th>
                  <th>BP</th>
                  <th>HR</th>
                  <th>SpO₂</th>
                  <th>RR</th>
                  <th>Sugar</th>
                  <th>Pain</th>
                  <th>Flag / notes</th>
                </tr>
              </thead>
              <tbody>
                {readings.map((r) => (
                  <tr key={r.id}>
                    <td className="nowrap">
                      {new Date(r.recorded_at).toLocaleString()}
                      {r.edited_at && <div className="muted small">edited {new Date(r.edited_at).toLocaleDateString()}</div>}
                    </td>
                    <td className="small">{r.nurse_name ?? "—"}</td>
                    <td>{r.temperature_c ?? "—"}</td>
                    <td className="nowrap">{r.bp_systolic || r.bp_diastolic ? `${r.bp_systolic ?? "—"}/${r.bp_diastolic ?? "—"}` : "—"}</td>
                    <td>{r.heart_rate ?? "—"}</td>
                    <td>{r.spo2 ?? "—"}</td>
                    <td>{r.respiratory_rate ?? "—"}</td>
                    <td>{r.blood_sugar ?? "—"}</td>
                    <td>{r.pain_level ?? "—"}</td>
                    <td className="small">
                      {r.is_abnormal ? (
                        <div>
                          <span className="badge high">Abnormal</span>
                          {r.abnormal_reasons && <div className="muted">{r.abnormal_reasons}</div>}
                        </div>
                      ) : (
                        <span className="badge low">Normal</span>
                      )}
                      {(r.observations || r.care_notes) && (
                        <div className="muted mt-4">{r.observations} {r.care_notes}</div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <SectionTitle>Consultations ({history.consultations.length})</SectionTitle>
          {history.consultations.length === 0 ? (
            <EmptyState title="No consultations" />
          ) : (
            history.consultations.map((c) => (
              <div key={c.consultation_id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 10 }}>
                <div className="row between" style={{ gap: 8 }}>
                  <strong>{new Date(c.created_at).toLocaleDateString()}</strong>
                  <div className="row" style={{ gap: 6 }}>
                    <StatusBadge status={c.status} />
                    <button
                      className="btn btn-secondary sm"
                      disabled={downloading !== null}
                      onClick={() => void save(`consult-${c.consultation_id}`, `/consultation/patients/${id}/consultations/${c.consultation_id}/pdf`, `consultation-${c.consultation_id}.pdf`)}
                    >
                      <FileDown size={13} aria-hidden /> PDF
                    </button>
                  </div>
                </div>
                {c.symptoms && <div className="small"><b>Symptoms:</b> {c.symptoms}{c.symptom_duration ? ` (${c.symptom_duration})` : ""}</div>}
                {c.observations && <div className="small"><b>Observations:</b> {c.observations}</div>}
                {c.diagnoses.length > 0 && <div className="small"><b>Diagnoses:</b> {c.diagnoses.join(", ")}</div>}
                {c.doctor_notes && <div className="small"><b>Doctor notes:</b> {c.doctor_notes}</div>}
                {c.advice && <div className="small"><b>Advice:</b> {c.advice}</div>}
                {c.follow_up_date && <div className="small"><b>Follow-up:</b> {c.follow_up_date}</div>}
                {c.amended_at && (
                  <div className="small muted">Amended {new Date(c.amended_at).toLocaleString()} — {c.amendment_reason}</div>
                )}
              </div>
            ))
          )}
        </div>

        <div className="card">
          <SectionTitle>Nursing care records</SectionTitle>
          {history.care_records.length === 0 ? (
            <EmptyState title="No nursing care records" body="Nurse-authored care entries appear here read-only." />
          ) : (
            history.care_records.map((c) => (
              <div key={c.id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div className="row between">
                  <strong>{c.nurse_name ?? "Nurse"}</strong>
                  <StatusBadge status={c.status} />
                </div>
                <div className="small">{c.care_details}</div>
                {c.notes && <div className="muted small">Note: {c.notes}</div>}
                <div className="muted small">
                  {new Date(c.created_at).toLocaleString()}
                  {c.completed_at ? ` · completed ${new Date(c.completed_at).toLocaleString()}` : ""}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="grid cols-2 mt-4">
        <div className="card">
          <SectionTitle>
            <FileText size={16} style={{ marginRight: 6, verticalAlign: -3 }} aria-hidden />
            Prescriptions ({history.prescriptions.length})
          </SectionTitle>
          {history.prescriptions.length === 0 ? (
            <EmptyState title="No prescriptions" />
          ) : (
            history.prescriptions.map((rx) => (
              <div key={rx.prescription_id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div className="row between">
                  <strong>{rx.prescription_id}</strong>
                  <StatusBadge status={rx.status} />
                </div>
                <ul className="small" style={{ margin: "4px 0 0 16px" }}>
                  {rx.items.map((item, i) => (
                    <li key={i}>
                      {item.medicine} — {item.dosage ?? ""} {item.frequency ?? ""} × {item.duration_days ?? "?"}d
                    </li>
                  ))}
                </ul>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <SectionTitle>Reports & nursing notes</SectionTitle>
          {history.reports.map((r) => (
            <div key={r.report_id} className="row between small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
              <div>
                <strong>{r.title}</strong>
                <div className="muted">{r.report_type ?? "Report"} · {r.report_date}</div>
              </div>
              <button
                className="btn btn-secondary sm"
                disabled={downloading !== null}
                onClick={() => void save(r.report_id, r.download_url, r.original_filename || `${r.title}.pdf`)}
              >
                <FileDown size={13} aria-hidden /> Open
              </button>
            </div>
          ))}
          {history.nursing_notes.map((n) => (
            <div key={n.id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
              <strong>{n.nurse_name ?? "Nurse"}</strong>{" "}
              <span className="muted">{new Date(n.created_at).toLocaleString()}</span>
              <div>{n.note}</div>
            </div>
          ))}
          {history.reports.length === 0 && history.nursing_notes.length === 0 && (
            <EmptyState title="Nothing recorded" />
          )}
        </div>
      </div>
    </div>
  );
}
