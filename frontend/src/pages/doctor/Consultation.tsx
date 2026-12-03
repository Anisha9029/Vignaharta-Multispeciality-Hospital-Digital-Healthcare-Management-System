import { useEffect, useState } from "react";
import { FileDown, FileUp } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { api, download, get, post } from "../../lib/api";
import { EmptyState, Field, PageHeader, Spinner, StatCard, useToast } from "../../components/ui";
import { AssignNurseModal } from "../../components/AssignNurseModal";

interface Summary {
  appointment_id: string;
  appointment_status: string;
  patient: {
    id: number;
    patient_id?: string;
    name?: string;
    blood_group?: string;
    allergies?: string;
    chronic_conditions?: string;
  };
  records: { id: number; symptoms?: string; observations?: string; doctor_notes?: string; created_at: string }[];
  vitals: { recorded_at: string; bp_systolic?: number; heart_rate?: number; temperature_c?: number; spo2?: number; is_abnormal: boolean }[];
  prescriptions: { prescription_id: string; status: string; items: { medicine: string }[] }[];
  diagnoses: { name: string; diagnosed_on: string }[];
  reports: { report_id: string; title: string; report_date: string; download_url?: string }[];
  consultations?: {
    consultation_id: number;
    status: string;
    symptoms?: string | null;
    symptom_duration?: string | null;
    observations?: string | null;
    advice?: string | null;
    doctor_notes?: string | null;
    follow_up_date?: string | null;
    created_at: string;
  }[];
}

interface MedOption {
  id: number;
  name: string;
}

interface RiskPrediction {
  probability: number;
  band: string;
  factors: { feature: string; score: number }[];
  explanation_type: string;
  model_version: string;
  trained_at?: string | null;
  generated_at: string;
  decision_support_only: boolean;
  limitations: string[];
  feature_notes: string[];
}

type RxItem = { medicine_id: number; dosage: string; frequency: string; duration_days: number; quantity: number; instructions: string };

export function Consultation() {
  const { appointmentId } = useParams<{ appointmentId: string }>();
  const navigate = useNavigate();
  const toast = useToast();

  const [summary, setSummary] = useState<Summary | null>(null);
  const [meds, setMeds] = useState<MedOption[]>([]);
  const [tab, setTab] = useState<"history" | "vitals">("history");

  const [symptoms, setSymptoms] = useState("");
  const [symptomDuration, setSymptomDuration] = useState("");
  const [observations, setObservations] = useState("");
  const [doctorNotes, setDoctorNotes] = useState("");
  const [advice, setAdvice] = useState("");
  const [followUp, setFollowUp] = useState("");
  const [attachments, setAttachments] = useState<string[]>([]);
  const [diagnoses, setDiagnoses] = useState<{ name: string; notes: string }[]>([]);
  const [newDiagnosis, setNewDiagnosis] = useState("");
  const [items, setItems] = useState<RxItem[]>([]);
  const [busy, setBusy] = useState(false);
  const [showNurseModal, setShowNurseModal] = useState(false);
  const [risk, setRisk] = useState<RiskPrediction | null>(null);
  const [riskBusy, setRiskBusy] = useState(false);
  const [reportTitle, setReportTitle] = useState("");
  const [reportType, setReportType] = useState("LAB");
  const [reportDate, setReportDate] = useState(new Date().toISOString().slice(0, 10));
  const [reportFile, setReportFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (!appointmentId) return;
    setRisk(null);
    get<Summary>(`/consultation/appointments/${appointmentId}/summary`)
      .then((s) => {
        setSummary(s);
        const latestConsult = s.consultations?.[0];
        if (latestConsult) {
          setSymptoms(latestConsult.symptoms ?? "");
          setSymptomDuration(latestConsult.symptom_duration ?? "");
          setObservations(latestConsult.observations ?? "");
          setAdvice(latestConsult.advice ?? "");
          setDoctorNotes(latestConsult.doctor_notes ?? "");
          setFollowUp(latestConsult.follow_up_date ?? "");
          return;
        }
        const latest = s.records[0];
        if (latest) {
          setSymptoms(latest.symptoms ?? "");
          setDoctorNotes(latest.doctor_notes ?? "");
        }
      })
      .catch(() => toast("Could not load patient summary", "error"));
    get<MedOption[]>("/pharmacy/medicines-list")
      .then((list) => setMeds(list.map((m) => ({ id: m.id, name: m.name }))))
      .catch(() => undefined);
  }, [appointmentId]);

  const showRisk = async () => {
    if (!appointmentId) return;
    setRiskBusy(true);
    try {
      const result = await post<RiskPrediction>(`/ml/predict/${appointmentId}`, {});
      setRisk(result);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not score appointment", "error");
    } finally {
      setRiskBusy(false);
    }
  };

  const uploadReport = async () => {
    if (!appointmentId || !summary || !reportFile) return;
    const form = new FormData();
    form.append("title", reportTitle || reportFile.name);
    form.append("report_type", reportType);
    form.append("report_date", reportDate);
    form.append("file", reportFile);
    setUploading(true);
    try {
      await api(`/reports/patients/${summary.patient.id}`, { method: "POST", body: form });
      const refreshed = await get<Summary>(`/consultation/appointments/${appointmentId}/summary`);
      setSummary(refreshed);
      setReportTitle("");
      setReportFile(null);
      toast("Report uploaded to the patient's record", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Report upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const downloadReport = async (reportId: string, url: string, title: string) => {
    try {
      await download(url, `${title.replace(/[^a-z0-9]+/gi, "-") || reportId}.pdf`);
      toast("Report downloaded", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "error");
    }
  };

  const save = async (complete: boolean) => {
    if (!appointmentId) return;
    if (complete && diagnoses.length === 0 && items.length === 0) {
      if (!confirm("No diagnosis or prescription added. Complete anyway?")) return;
    }
    setBusy(true);
    try {
      await post(`/consultation/appointments/${appointmentId}/notes`, {
        symptoms: symptoms || null,
        symptom_duration: symptomDuration || null,
        observations: observations || null,
        doctor_notes: doctorNotes || null,
        advice: advice || null,
        follow_up_date: followUp || null,
        diagnoses: diagnoses.map((d) => ({ name: d.name, notes: d.notes || null })),
        prescription_items: items.map((i) => ({
          medicine_id: i.medicine_id,
          dosage: i.dosage || null,
          frequency: i.frequency || null,
          duration_days: i.duration_days || null,
          quantity: i.quantity,
          instructions: i.instructions || null,
        })),
        attachment_report_ids: attachments,
        complete,
      });
      toast(complete ? "Consultation completed" : "Draft saved", "success");
      if (complete) navigate("/doctor");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Save failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (!summary) return <Spinner label="Loading consultation…" />;

  return (
    <>
      <PageHeader
        title="Consultation"
        sub={summary?.appointment_id}
        actions={
          <div className="row">
            <button className="btn btn-secondary" onClick={() => void showRisk()} disabled={riskBusy}>
              {riskBusy ? "Scoring…" : "Show ML risk"}
            </button>
            <button className="btn btn-secondary" onClick={() => setShowNurseModal(true)}>
              Assign nurse
            </button>
            <button className="btn btn-secondary" onClick={() => save(false)} disabled={busy}>
              Save draft
            </button>
            <button className="btn btn-primary" onClick={() => save(true)} disabled={busy}>
              {busy ? "Saving…" : "Complete consultation"}
            </button>
          </div>
        }
      />

      {risk && (
        <div className="card mb-4">
          <div className="row between">
            <h2 style={{ margin: 0 }}>No-show risk (decision support)</h2>
            <span className={`badge ${risk.band.toLowerCase()}`}>{risk.band} risk</span>
          </div>
          <div className="grid cols-3 mt-4">
            <StatCard label="Probability" value={`${(risk.probability * 100).toFixed(1)}%`} tone="info" />
            <StatCard label="Model version" value={risk.model_version} />
            <StatCard label="Scored at" value={new Date(risk.generated_at).toLocaleString()} />
          </div>
          <p className="small muted mt-4">
            Trained at: {risk.trained_at ? new Date(risk.trained_at).toLocaleString() : "—"} · Explanations: {risk.explanation_type.replace(/_/g, " ")}
          </p>
          {risk.feature_notes.length > 0 && (
            <p className="small muted">{risk.feature_notes.join(" ")}</p>
          )}
          <h3 className="mt-4">Top model features</h3>
          <div className="table-wrap">
            <table className="data">
              <thead><tr><th>Feature</th><th>Importance</th></tr></thead>
              <tbody>
                {risk.factors.map((factor) => (
                  <tr key={factor.feature}>
                    <td>{factor.feature.replace(/_/g, " ")}</td>
                    <td>{factor.score.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small muted mt-4">
            These are global model importances, not a case-specific or causal explanation. This score never
            changes an appointment status; staff must review it.
          </p>
          <ul className="small muted" style={{ marginTop: 6 }}>
            {risk.limitations.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
      )}

      <div className="grid cols-3">
        {/* Left: patient context */}
        <div className="stack">
          <div className="card">
            <h3>Patient</h3>
            <strong>{summary.patient.name}</strong>
            <div className="small muted">{summary.patient.patient_id}</div>
            <div className="small mt-4">
              <b>Blood:</b> {summary.patient.blood_group ?? "—"}
            </div>
            <div className="small">
              <b>Allergies:</b> {summary.patient.allergies ?? "none"}
            </div>
            <div className="small">
              <b>Chronic:</b> {summary.patient.chronic_conditions ?? "none"}
            </div>
          </div>

          <div className="card">
            <h3>Upload report</h3>
            <p className="muted small">
              Files are stored in private hospital storage, not a public folder.
            </p>
            <Field label="Title">
              <input
                value={reportTitle}
                onChange={(e) => setReportTitle(e.target.value)}
                placeholder="e.g. Complete blood count"
              />
            </Field>
            <div className="grid cols-2">
              <Field label="Category">
                <select value={reportType} onChange={(e) => setReportType(e.target.value)}>
                  {["LAB", "IMAGING", "PRESCRIPTION", "OTHER"].map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </Field>
              <Field label="Report date">
                <input type="date" value={reportDate} onChange={(e) => setReportDate(e.target.value)} />
              </Field>
            </div>
            <Field label="PDF, PNG or JPEG" hint="Maximum 10 MB; validated by the server">
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                onChange={(e) => setReportFile(e.target.files?.[0] ?? null)}
              />
            </Field>
            <button
              className="btn btn-secondary sm"
              disabled={uploading || !reportFile}
              onClick={() => void uploadReport()}
            >
              <FileUp size={14} aria-hidden /> {uploading ? "Uploading…" : "Upload report"}
            </button>
          </div>

          <div className="card">
            <h3>Attach to this consultation</h3>
            <p className="muted small">Selected reports are linked to this encounter.</p>
            {summary.reports.length === 0 && <p className="muted small">No reports uploaded yet.</p>}
            {summary.reports.map((r) => (
              <label key={r.report_id} className="row small" style={{ gap: 8, alignItems: "center", marginBottom: 6 }}>
                <input
                  type="checkbox"
                  checked={attachments.includes(r.report_id)}
                  onChange={(e) =>
                    setAttachments((list) =>
                      e.target.checked ? [...list, r.report_id] : list.filter((id) => id !== r.report_id),
                    )
                  }
                />
                <span>{r.title} <span className="muted">{r.report_date}</span></span>
              </label>
            ))}
          </div>

          <div className="card">
            <div className="tabs">
              <button className={tab === "history" ? "active" : ""} onClick={() => setTab("history")}>
                History
              </button>
              <button className={tab === "vitals" ? "active" : ""} onClick={() => setTab("vitals")}>
                Vitals & files
              </button>
            </div>
            {tab === "history" && (
              <>
                {summary.diagnoses.length === 0 && <EmptyState title="No prior diagnoses" />}
                {summary.diagnoses.map((d, i) => (
                  <div key={i} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                    <b>{d.name}</b> <span className="muted">{d.diagnosed_on}</span>
                  </div>
                ))}
                {summary.prescriptions.map((p) => (
                  <div key={p.prescription_id} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                    <b>{p.prescription_id}</b> <span className="muted">{p.status}</span>
                    <div className="muted">{p.items.map((i) => i.medicine).join(", ")}</div>
                  </div>
                ))}
              </>
            )}
            {tab === "vitals" && (
              <>
                {summary.vitals.slice(0, 6).map((v, i) => (
                  <div key={i} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                    {new Date(v.recorded_at).toLocaleString()} — {v.temperature_c ?? "—"}°C, {v.bp_systolic ?? "—"}/{v.heart_rate ?? "—"}, SpO₂ {v.spo2 ?? "—"}
                    {v.is_abnormal && <span className="badge high" style={{ marginLeft: 6 }}>Abnormal</span>}
                  </div>
                ))}
                {summary.reports.map((r) => (
                  <div key={r.report_id} className="row between small mb-4">
                    <div>
                      📄 {r.title} <span className="muted">{r.report_date}</span>
                    </div>
                    {r.download_url && (
                      <button
                        className="btn btn-secondary sm"
                        onClick={() => void downloadReport(r.report_id, r.download_url!, r.title)}
                      >
                        <FileDown size={14} aria-hidden /> PDF
                      </button>
                    )}
                  </div>
                ))}
                {summary.vitals.length === 0 && summary.reports.length === 0 && (
                  <EmptyState title="No vitals or reports yet" />
                )}
              </>
            )}
          </div>
        </div>

        {/* Center: notes */}
        <div className="card">
          <h3>Consultation notes</h3>
          <Field label="Symptoms (as described)">
            <textarea rows={3} value={symptoms} onChange={(e) => setSymptoms(e.target.value)} />
          </Field>
          <Field label="Symptom duration" hint="e.g. 3 days, 2 weeks">
            <input value={symptomDuration} onChange={(e) => setSymptomDuration(e.target.value)} placeholder="e.g. 3 days" />
          </Field>
          <Field label="Observations">
            <textarea rows={3} value={observations} onChange={(e) => setObservations(e.target.value)} />
          </Field>
          <Field label="Doctor notes">
            <textarea rows={4} value={doctorNotes} onChange={(e) => setDoctorNotes(e.target.value)} />
          </Field>
          <Field label="Advice to patient">
            <textarea rows={2} value={advice} onChange={(e) => setAdvice(e.target.value)} />
          </Field>
          <Field label="Follow-up date" hint="Optional">
            <input type="date" value={followUp} onChange={(e) => setFollowUp(e.target.value)} />
          </Field>
        </div>

        {/* Right: diagnoses + prescription */}
        <div className="stack">
          <div className="card">
            <h3>Diagnoses</h3>
            {diagnoses.length === 0 && <p className="muted small">None added yet.</p>}
            {diagnoses.map((d, i) => (
              <div key={i} className="row between small mb-4">
                <span>{d.name}</span>
                <button className="btn btn-danger sm" onClick={() => setDiagnoses((x) => x.filter((_, j) => j !== i))}>
                  Remove
                </button>
              </div>
            ))}
            <div className="row">
              <input
                style={{ flex: 1, padding: "8px 10px", border: "1px solid var(--border)", borderRadius: 6 }}
                placeholder="Add diagnosis…"
                value={newDiagnosis}
                onChange={(e) => setNewDiagnosis(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && newDiagnosis.trim()) {
                    setDiagnoses((d) => [...d, { name: newDiagnosis.trim(), notes: "" }]);
                    setNewDiagnosis("");
                  }
                }}
              />
              <button
                className="btn btn-secondary sm"
                onClick={() => {
                  if (newDiagnosis.trim()) {
                    setDiagnoses((d) => [...d, { name: newDiagnosis.trim(), notes: "" }]);
                    setNewDiagnosis("");
                  }
                }}
              >
                Add
              </button>
            </div>
          </div>

          <div className="card">
            <h3>Prescription</h3>
            {items.length === 0 && <p className="muted small">No medicines added.</p>}
            {items.map((it, i) => (
              <div key={i} className="small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 6 }}>
                <div className="row between">
                  <b>{meds.find((m) => m.id === it.medicine_id)?.name ?? `#${it.medicine_id}`}</b>
                  <button className="btn btn-danger sm" onClick={() => setItems((x) => x.filter((_, j) => j !== i))}>
                    ×
                  </button>
                </div>
                <span className="muted">
                  {it.dosage} · {it.frequency} · {it.duration_days} days · qty {it.quantity}
                </span>
              </div>
            ))}
            <AddMedItem meds={meds} onAdd={(item) => setItems((x) => [...x, item])} />
          </div>
        </div>
      </div>
      {showNurseModal && summary?.patient && (
        <AssignNurseModal
          patientId={summary.patient.id}
          patientName={summary.patient.name ?? "Patient"}
          appointmentId={undefined}
          onClose={() => setShowNurseModal(false)}
          onSaved={() => toast("Assignment saved", "success")}
        />
      )}
    </>
  );
}

function AddMedItem({ meds, onAdd }: { meds: MedOption[]; onAdd: (item: RxItem) => void }) {
  const [medicine_id, setMedicineId] = useState<number>(0);
  const [dosage, setDosage] = useState("1 tablet");
  const [frequency, setFrequency] = useState("Twice a day");
  const [duration, setDuration] = useState(5);
  const [quantity, setQuantity] = useState(10);
  const [instructions, setInstructions] = useState("");

  useEffect(() => {
    if (!medicine_id && meds[0]) setMedicineId(meds[0].id);
  }, [meds, medicine_id]);

  const inputStyle: React.CSSProperties = { padding: 8, borderRadius: 6, border: "1px solid var(--border)" };

  return (
    <div className="stack" style={{ gap: 8 }}>
      <select style={inputStyle} value={medicine_id} onChange={(e) => setMedicineId(Number(e.target.value))}>
        {meds.length === 0 && <option value={0}>No medicines in inventory</option>}
        {meds.map((m) => (
          <option key={m.id} value={m.id}>
            {m.name}
          </option>
        ))}
      </select>
      <div className="row">
        <input style={{ ...inputStyle, flex: 1 }} value={dosage} onChange={(e) => setDosage(e.target.value)} placeholder="Dosage" />
        <input style={{ ...inputStyle, flex: 1 }} value={frequency} onChange={(e) => setFrequency(e.target.value)} placeholder="Frequency" />
      </div>
      <div className="row">
        <input type="number" min={1} style={{ ...inputStyle, width: 84 }} value={duration} onChange={(e) => setDuration(Number(e.target.value))} title="Days" />
        <input type="number" min={1} style={{ ...inputStyle, width: 84 }} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} title="Quantity" />
        <button
          className="btn btn-secondary sm"
          disabled={!medicine_id}
          onClick={() => onAdd({ medicine_id, dosage, frequency, duration_days: duration, quantity, instructions })}
        >
          Add medicine
        </button>
      </div>
      <input
        style={inputStyle}
        value={instructions}
        onChange={(e) => setInstructions(e.target.value)}
        placeholder="Administration instructions (e.g. after food)"
      />
    </div>
  );
}

