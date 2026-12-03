import { useEffect, useState } from "react";
import { Activity, FileDown, HeartPulse, Pill, Stethoscope } from "lucide-react";
import { download, get } from "../../lib/api";
import {
  EmptyState,
  PageHeader,
  SectionTitle,
  Spinner,
  StatCard,
  StatusBadge,
  useToast,
} from "../../components/ui";

interface Consultation {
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
}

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

interface History {
  patient: { id: number; patient_id?: string | null; name?: string | null; blood_group?: string | null; allergies?: string | null; chronic_conditions?: string | null };
  consultations: Consultation[];
  diagnoses: { name: string; notes?: string | null; diagnosed_on: string }[];
  vitals: Vital[];
  prescriptions: { prescription_id: string; status: string; created_at: string; items: { medicine: string; dosage?: string; frequency?: string; duration_days?: number; quantity: number }[] }[];
  reports: { report_id: string; title: string; report_type?: string; report_date: string; download_url: string; original_filename?: string }[];
  nursing_notes: { id: number; note: string; nurse_name?: string | null; created_at: string }[];
  care_records: { id: number; care_details: string; notes?: string | null; status: string; nurse_name?: string | null; created_at: string; completed_at?: string | null }[];
  timeline: { date: string; type: string; title: string; summary?: string | null; source_id?: string | null }[];
}

export function MedicalHistory() {
  const [data, setData] = useState<History | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState<string | null>(null);
  const toast = useToast();

  useEffect(() => {
    get<History>("/patients/me/medical-history")
      .then(setData)
      .catch((err) => toast(err instanceof Error ? err.message : "Could not load history", "error"))
      .finally(() => setLoading(false));
  }, []);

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

  if (loading) return <Spinner label="Loading your medical history…" />;
  if (!data) return <EmptyState title="History unavailable" body="Please refresh and try again." />;

  const abnormal = data.vitals.filter((v) => v.is_abnormal).length;

  return (
    <div className="page-enter">
      <PageHeader
        title="My medical history"
        sub="Consultations, vitals, prescriptions, reports and nursing updates — only your records"
        actions={
          <button
            className="btn btn-primary"
            disabled={downloading !== null}
            onClick={() => void save("history", "/patients/me/medical-history/pdf", "medical-history.pdf")}
          >
            <FileDown size={16} aria-hidden /> {downloading === "history" ? "Preparing…" : "Download full history"}
          </button>
        }
      />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Consultations" value={data.consultations.length} icon={Stethoscope} />
        <StatCard label="Vitals recorded" value={data.vitals.length} icon={HeartPulse} tone={abnormal > 0 ? "warn" : "ok"} />
        <StatCard label="Prescriptions" value={data.prescriptions.length} icon={Pill} />
        <StatCard label="Nursing updates" value={data.care_records.length + data.nursing_notes.length} icon={Activity} />
      </div>

      <div className="card mb-4">
        <SectionTitle>Profile snapshot</SectionTitle>
        <div className="grid cols-4">
          <div><span className="muted small">Patient ID</span><div><strong>{data.patient.patient_id ?? "—"}</strong></div></div>
          <div><span className="muted small">Blood group</span><div><strong>{data.patient.blood_group ?? "—"}</strong></div></div>
          <div><span className="muted small">Allergies</span><div>{data.patient.allergies ?? "None recorded"}</div></div>
          <div><span className="muted small">Chronic conditions</span><div>{data.patient.chronic_conditions ?? "None recorded"}</div></div>
        </div>
      </div>

      <div className="card mb-4">
        <SectionTitle>Consultations</SectionTitle>
        {data.consultations.length === 0 ? (
          <EmptyState title="No consultations yet" body="Your visit summaries appear here after a completed consultation." />
        ) : (
          data.consultations.map((c) => (
            <div key={c.consultation_id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 10 }}>
              <div className="row between" style={{ gap: 8 }}>
                <strong>{new Date(c.created_at).toLocaleDateString(undefined, { day: "numeric", month: "long", year: "numeric" })}</strong>
                <div className="row" style={{ gap: 6 }}>
                  <StatusBadge status={c.status} />
                  <button
                    className="btn btn-secondary sm"
                    disabled={downloading !== null}
                    onClick={() => void save(`c-${c.consultation_id}`, `/patients/me/consultations/${c.consultation_id}/pdf`, `consultation-${c.consultation_id}.pdf`)}
                  >
                    <FileDown size={13} aria-hidden /> PDF
                  </button>
                </div>
              </div>
              {c.symptoms && <div className="small"><b>Symptoms:</b> {c.symptoms}{c.symptom_duration ? ` · duration ${c.symptom_duration}` : ""}</div>}
              {c.diagnoses.length > 0 && <div className="small"><b>Diagnoses:</b> {c.diagnoses.join(", ")}</div>}
              {c.advice && <div className="small"><b>Advice:</b> {c.advice}</div>}
              {c.doctor_notes && <div className="small"><b>Doctor notes:</b> {c.doctor_notes}</div>}
              {c.follow_up_date && <div className="small"><b>Follow-up:</b> {c.follow_up_date}</div>}
              {c.amended_at && (
                <div className="small muted">Amended {new Date(c.amended_at).toLocaleString()} — {c.amendment_reason}</div>
              )}
            </div>
          ))
        )}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <SectionTitle>Vitals history</SectionTitle>
          {data.vitals.length === 0 ? (
            <EmptyState title="No vitals recorded" />
          ) : (
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr><th>When</th><th>Temp</th><th>BP</th><th>HR</th><th>SpO₂</th><th>Flag</th></tr>
                </thead>
                <tbody>
                  {data.vitals.map((v, i) => (
                    <tr key={i}>
                      <td className="nowrap">{new Date(v.recorded_at).toLocaleString()}</td>
                      <td>{v.temperature_c ?? "—"}</td>
                      <td>{v.bp_systolic || v.bp_diastolic ? `${v.bp_systolic ?? "—"}/${v.bp_diastolic ?? "—"}` : "—"}</td>
                      <td>{v.heart_rate ?? "—"}</td>
                      <td>{v.spo2 ?? "—"}</td>
                      <td>{v.is_abnormal ? <span className="badge high">Abnormal</span> : <span className="badge low">Normal</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <SectionTitle>Prescriptions</SectionTitle>
          {data.prescriptions.length === 0 ? (
            <EmptyState title="No prescriptions" />
          ) : (
            data.prescriptions.map((rx) => (
              <div key={rx.prescription_id} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div className="row between">
                  <strong>{rx.prescription_id}</strong>
                  <StatusBadge status={rx.status} />
                </div>
                <ul className="small" style={{ margin: "4px 0 0 16px" }}>
                  {rx.items.map((item, i) => (
                    <li key={i}>{item.medicine} — {item.dosage ?? ""} {item.frequency ?? ""} × {item.duration_days ?? "?"}d</li>
                  ))}
                </ul>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="grid cols-2 mt-4">
        <div className="card">
          <SectionTitle>Reports</SectionTitle>
          {data.reports.length === 0 ? (
            <EmptyState title="No reports" />
          ) : (
            data.reports.map((r) => (
              <div key={r.report_id} className="row between small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div>
                  <strong>{r.title}</strong>
                  <div className="muted">{r.report_type ?? "Report"} · {r.report_date}</div>
                </div>
                <button
                  className="btn btn-secondary sm"
                  disabled={downloading !== null}
                  onClick={() => void save(r.report_id, r.download_url, r.original_filename || `${r.title}.pdf`)}
                >
                  <FileDown size={13} aria-hidden /> Download
                </button>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <SectionTitle>Nursing updates</SectionTitle>
          {data.care_records.length === 0 && data.nursing_notes.length === 0 ? (
            <EmptyState title="No nursing updates" />
          ) : (
            <>
              {data.care_records.map((c) => (
                <div key={`care-${c.id}`} className="mb-4 small" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                  <div className="row between">
                    <strong>{c.nurse_name ?? "Nurse"}</strong>
                    <StatusBadge status={c.status} />
                  </div>
                  <div>{c.care_details}</div>
                  {c.notes && <div className="muted">{c.notes}</div>}
                  <div className="muted">{new Date(c.created_at).toLocaleString()}</div>
                </div>
              ))}
              {data.nursing_notes.map((n) => (
                <div key={`note-${n.id}`} className="mb-4 small" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                  <strong>{n.nurse_name ?? "Nurse"}</strong>{" "}
                  <span className="muted">{new Date(n.created_at).toLocaleString()}</span>
                  <div>{n.note}</div>
                </div>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
