import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, FileDown, RefreshCw } from "lucide-react";
import { download, get } from "../../lib/api";
import {
  EmptyState,
  PageHeader,
  SectionTitle,
  Spinner,
  StatusBadge,
  useToast,
} from "../../components/ui";

interface Summary {
  patient: { id: number; patient_id?: string | null; name?: string | null; blood_group?: string | null; allergies?: string | null; chronic_conditions?: string | null };
  consultations: Array<{
    consultation_id: number;
    status: string;
    symptoms?: string | null;
    symptom_duration?: string | null;
    observations?: string | null;
    diagnosis?: string | null;
    advice?: string | null;
    doctor_notes?: string | null;
    follow_up_date?: string | null;
    created_at: string;
    diagnoses?: string[];
  }>;
  prescriptions: Array<{ prescription_id: string; status: string; created_at: string; items: Array<{ medicine: string; dosage?: string; frequency?: string; duration_days?: number; quantity: number }> }>;
  reports: Array<{ report_id: string; title: string; report_type?: string; report_date: string; download_url: string; original_filename?: string }>;
  care_records: Array<{ id: number; care_details: string; notes?: string | null; status: string; nurse_name?: string | null; created_at: string; completed_at?: string | null }>;
  nursing_notes: Array<{ id: number; note: string; nurse_name?: string | null; created_at: string }>;
  vitals: Array<{ id: number; recorded_at: string; temperature_c?: number | null; bp_systolic?: number | null; bp_diastolic?: number | null; heart_rate?: number | null; spo2?: number | null; blood_sugar?: number | null; weight_kg?: number | null; is_abnormal?: boolean; recorded_by_user_name?: string | null; notes?: string | null; observations?: string | null; care_notes?: string | null }>;
}

interface CareInstruction { id: number; instruction: string; is_done: boolean; created_at?: string | null }

export function NursePatientDetail() {
  const { patientId } = useParams();
  const id = Number(patientId);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [instructions, setInstructions] = useState<CareInstruction[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [s, ci] = await Promise.all([
        get<Summary>(`/consultation/patients/${id}/summary`),
        get<CareInstruction[]>(`/nurse/patients/${id}/care-instructions`).catch(() => []),
      ]);
      setSummary(s);
      setInstructions(ci);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load patient details", "error");
    } finally {
      setLoading(false);
    }
  }, [id, toast]);

  useEffect(() => { void load(); }, [load]);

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

  if (loading) return <Spinner label="Loading patient…" />;
  if (!summary) return <EmptyState title="Patient not available" body="This patient may not be assigned to you, or the record was not found." />;

  const p = summary.patient;
  const latestVitals = summary.vitals?.[0];
  return (
    <div className="page-enter">
      <PageHeader
        breadcrumb={<Link to="/nurse" className="small row" style={{ gap: 6, marginBottom: 8 }}><ArrowLeft size={14} aria-hidden /> Back to ward assignments</Link>}
        title={p.name ?? "Patient"}
        sub={`${p.patient_id ?? ""} • Blood ${p.blood_group ?? "—"} • Allergies ${p.allergies ?? "none"}`}
        actions={
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <button className="btn btn-secondary sm" disabled={downloading !== null} onClick={() => void save("summary", `/nurse/patients/${id}/care-records/pdf`, `nursing-care-${id}.pdf`)}>
              <FileDown size={14} aria-hidden /> Clinical summary PDF
            </button>
            <button className="btn btn-secondary sm" disabled={downloading !== null} onClick={() => void load()}>
              <RefreshCw size={14} aria-hidden /> Refresh
            </button>
          </div>
        }
      />

      <div className="grid cols-2 mb-4">
        <div className="card">
          <SectionTitle>Patient information</SectionTitle>
          <div className="small"><b>Name:</b> {p.name}</div>
          <div className="small"><b>ID:</b> {p.patient_id}</div>
          <div className="small"><b>Blood group:</b> {p.blood_group ?? "—"}</div>
          <div className="small"><b>Allergies:</b> {p.allergies ?? "—"}</div>
          <div className="small"><b>Chronic conditions:</b> {p.chronic_conditions ?? "—"}</div>
        </div>
        <div className="card">
          <SectionTitle>Latest vitals</SectionTitle>
          {!latestVitals ? <EmptyState title="No vitals" /> : (
            <div className="small">
              <div><b>Recorded:</b> {new Date(latestVitals.recorded_at).toLocaleString()}</div>
              <div>Temp: {latestVitals.temperature_c ?? "—"} °C</div>
              <div>BP: {latestVitals.bp_systolic ?? "—"}/{latestVitals.bp_diastolic ?? "—"}</div>
              <div>HR: {latestVitals.heart_rate ?? "—"} bpm</div>
              <div>SpO₂: {latestVitals.spo2 ?? "—"}%</div>
              <div>Blood sugar: {latestVitals.blood_sugar ?? "—"} mg/dL</div>
              <div>Weight: {latestVitals.weight_kg ?? "—"} kg</div>
              <div>By: {latestVitals.recorded_by_user_name ?? "Nurse"}</div>
              {latestVitals.is_abnormal && <StatusBadge status="ABNORMAL" />}
            </div>
          )}
        </div>
      </div>

      <div className="card mb-4">
        <SectionTitle>Doctor consultation history</SectionTitle>
        {summary.consultations.length === 0 ? <EmptyState title="No consultations" /> : summary.consultations.map((c) => (
          <div key={c.consultation_id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 10 }}>
            <div className="row between"><strong>{new Date(c.created_at).toLocaleDateString()}</strong><StatusBadge status={c.status} /></div>
            {c.symptoms && <div className="small"><b>Symptoms:</b> {c.symptoms}{c.symptom_duration ? ` (${c.symptom_duration})` : ""}</div>}
            {c.observations && <div className="small"><b>Observations:</b> {c.observations}</div>}
            {(c.diagnoses?.length || c.diagnosis) && <div className="small"><b>Diagnosis:</b> {(c.diagnoses && c.diagnoses.length ? c.diagnoses.join(", ") : c.diagnosis)}</div>}
            {c.doctor_notes && <div className="small"><b>Doctor notes / care instructions:</b> {c.doctor_notes}</div>}
            {c.advice && <div className="small"><b>Advice:</b> {c.advice}</div>}
            {c.follow_up_date && <div className="small"><b>Follow-up:</b> {c.follow_up_date}</div>}
          </div>
        ))}
      </div>

      <div className="grid cols-2 mb-4">
        <div className="card">
          <SectionTitle>Doctor care instructions</SectionTitle>
          {instructions.length === 0 ? <EmptyState title="No care instructions" body="Doctor-authored care instructions will appear here." /> : instructions.map((i) => (
            <div key={i.id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
              <div>{i.instruction}</div>
              <StatusBadge status={i.is_done ? "DONE" : "PENDING"} />
            </div>
          ))}
        </div>
        <div className="card">
          <SectionTitle>Prescriptions</SectionTitle>
          {summary.prescriptions.length === 0 ? <EmptyState title="No prescriptions" /> : summary.prescriptions.map((rx) => (
            <div key={rx.prescription_id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
              <div className="row between"><strong>{rx.prescription_id}</strong><StatusBadge status={rx.status} /></div>
              <ul style={{ margin: "4px 0 0 16px" }}>{rx.items.map((it, i) => <li key={i}>{it.medicine} {it.dosage ?? ""} {it.frequency ?? ""}</li>)}</ul>
            </div>
          ))}
        </div>
      </div>

      <div className="grid cols-2 mb-4">
        <div className="card">
          <SectionTitle>Previous vital readings</SectionTitle>
          {summary.vitals.length === 0 ? <EmptyState title="No vitals" /> : (
            <div className="table-wrap"><table className="data"><thead><tr><th>When</th><th>Temp</th><th>BP</th><th>HR</th><th>SpO₂</th><th>Sugar</th><th>By</th></tr></thead><tbody>
              {summary.vitals.slice(0, 20).map((v) => (
                <tr key={v.id}><td className="nowrap">{new Date(v.recorded_at).toLocaleString()}</td><td>{v.temperature_c ?? "—"}</td><td>{v.bp_systolic ?? "—"}/{v.bp_diastolic ?? "—"}</td><td>{v.heart_rate ?? "—"}</td><td>{v.spo2 ?? "—"}</td><td>{v.blood_sugar ?? "—"}</td><td className="small">{v.recorded_by_user_name ?? "—"}</td></tr>
              ))}
            </tbody></table></div>
          )}
        </div>
        <div className="card">
          <SectionTitle>Reports / nursing observations</SectionTitle>
          {summary.reports.map((r) => (
            <div key={r.report_id} className="row between small mb-4"><div><strong>{r.title}</strong><div className="muted">{r.report_type ?? "Report"} · {r.report_date}</div></div></div>
          ))}
          {summary.nursing_notes.map((n) => (
            <div key={n.id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}><strong>{n.nurse_name ?? "Nurse"}</strong> <span className="muted">{new Date(n.created_at).toLocaleString()}</span><div>{n.note}</div></div>
          ))}
          {summary.care_records.map((c) => (
            <div key={c.id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}><strong>{c.nurse_name ?? "Nurse"}</strong> <StatusBadge status={c.status} /><div>{c.care_details}</div>{c.notes && <div className="muted">{c.notes}</div>}</div>
          ))}
          {summary.reports.length === 0 && summary.nursing_notes.length === 0 && summary.care_records.length === 0 && <EmptyState title="No reports or nursing observations" />}
        </div>
      </div>
    </div>
  );
}
