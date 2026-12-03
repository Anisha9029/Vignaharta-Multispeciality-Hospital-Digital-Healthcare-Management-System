import { useEffect, useState } from "react";
import { Activity, FileDown, FileText } from "lucide-react";
import { download, get } from "../../lib/api";
import { EmptyState, PageHeader, SectionTitle, Spinner, useToast } from "../../components/ui";

interface RecordsData {
  records: { date: string; doctor?: string; symptoms?: string; observations?: string; advice?: string }[];
  diagnoses: { name: string; notes?: string; diagnosed_on: string }[];
}
interface Vital {
  recorded_at: string;
  temperature_c?: number;
  bp_systolic?: number;
  bp_diastolic?: number;
  heart_rate?: number;
  spo2?: number;
  bmi?: number;
  blood_sugar?: number;
  is_abnormal: boolean;
}
interface PatientProfile {
  patient_id: number;
}
interface Report {
  report_id: string;
  title: string;
  report_type?: string;
  report_date: string;
  original_filename?: string;
  doctor_name?: string;
  download_url: string;
}
interface GeneratedDocument {
  type: string;
  title: string;
  date?: string | null;
  url: string;
}

export function MyRecords() {
  const [data, setData] = useState<RecordsData | null>(null);
  const [vitals, setVitals] = useState<Vital[]>([]);
  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [reports, setReports] = useState<Report[]>([]);
  const [documents, setDocuments] = useState<GeneratedDocument[]>([]);
  const [downloading, setDownloading] = useState<string | null>(null);
  const toast = useToast();

  useEffect(() => {
    get<RecordsData>("/patients/me/records").then(setData).catch(() => toast("Failed to load records", "error"));
    get<Vital[]>("/patients/me/vitals").then(setVitals).catch(() => undefined);
    get<PatientProfile>("/patients/me/profile").then(setProfile).catch(() => undefined);
    get<Report[]>("/patients/me/reports").then(setReports).catch(() => undefined);
    get<GeneratedDocument[]>("/patients/me/documents").then(setDocuments).catch(() => undefined);
  }, []);

  const saveFile = async (key: string, path: string, filename: string) => {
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

  if (!data) return <Spinner label="Loading your records…" />;

  return (
    <div className="page-enter">
      <PageHeader
        title="My records"
        sub="Diagnoses, visit summaries, reports and vitals history"
        actions={
          <button
            className="btn btn-secondary"
            disabled={!profile || downloading !== null}
            onClick={() => profile && void saveFile(
              "summary",
              `/patients/${profile.patient_id}/records-pdf`,
              "medical-summary.pdf",
            )}
          >
            <FileDown size={16} aria-hidden /> {downloading === "summary" ? "Preparing…" : "Download summary"}
          </button>
        }
      />

      <div className="grid cols-2">
        <div className="card">
          <SectionTitle>Diagnoses</SectionTitle>
          {data.diagnoses.length === 0 ? (
            <EmptyState title="No diagnoses yet" body="They appear after your first consultation." />
          ) : (
            data.diagnoses.map((d, i) => (
              <div key={i} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <strong>{d.name}</strong> <span className="muted small">{d.diagnosed_on}</span>
                {d.notes && <div className="small">{d.notes}</div>}
              </div>
            ))
          )}
        </div>

        <div className="card">
          <SectionTitle>Visit summaries</SectionTitle>
          {data.records.length === 0 ? (
            <EmptyState title="No completed visits yet" />
          ) : (
            data.records.map((r, i) => (
              <div key={i} className="mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <strong>{r.date}</strong> {r.doctor && <span className="muted small">· {r.doctor}</span>}
                {r.symptoms && <div className="small"><b>Symptoms:</b> {r.symptoms}</div>}
                {r.advice && <div className="small"><b>Advice:</b> {r.advice}</div>}
              </div>
            ))
          )}
        </div>
      </div>

      <div className="grid cols-2 mt-4">
        <div className="card">
          <SectionTitle>
            <FileText size={16} style={{ marginRight: 6, verticalAlign: -3 }} aria-hidden />
            Medical reports
          </SectionTitle>
          {reports.length === 0 ? (
            <EmptyState title="No reports uploaded" body="Your doctor can upload lab and diagnostic reports here." />
          ) : (
            reports.map((r) => (
              <div key={r.report_id} className="row between small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div>
                  <strong>{r.title}</strong>
                  <div className="muted">
                    {r.report_type ?? "REPORT"} · {r.report_date}
                    {r.doctor_name ? ` · ${r.doctor_name}` : ""}
                  </div>
                </div>
                <button
                  className="btn btn-secondary sm"
                  disabled={downloading !== null}
                  onClick={() => void saveFile(r.report_id, r.download_url, r.original_filename || `${r.title}.pdf`)}
                >
                  <FileDown size={14} aria-hidden /> Download
                </button>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <SectionTitle>Generated documents</SectionTitle>
          {documents.length === 0 ? (
            <EmptyState title="No documents yet" body="Summaries and invoices appear after a consultation." />
          ) : (
            documents.map((doc, i) => (
              <div key={`${doc.type}-${i}`} className="row between small mb-4" style={{ borderBottom: "1px solid var(--border)", paddingBottom: 8 }}>
                <div>
                  <strong>{doc.title}</strong>
                  <div className="muted">{doc.type}{doc.date ? ` · ${doc.date}` : ""}</div>
                </div>
                <button
                  className="btn btn-secondary sm"
                  disabled={downloading !== null}
                  onClick={() => void saveFile(`${doc.type}-${i}`, doc.url, `${doc.title.replace(/[^a-z0-9]+/gi, "-")}.pdf`)}
                >
                  <FileDown size={14} aria-hidden /> PDF
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="card mt-4">
        <div className="card-header">
          <SectionTitle>
            <Activity size={16} style={{ marginRight: 6, verticalAlign: -3 }} aria-hidden />
            Vitals history
          </SectionTitle>
        </div>
        {vitals.length === 0 ? (
          <EmptyState title="No vitals recorded" body="Your nurse records these during visits." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Temp °C</th>
                  <th>BP</th>
                  <th>HR</th>
                  <th>SpO₂</th>
                  <th>BMI</th>
                  <th>Sugar</th>
                  <th>Flag</th>
                </tr>
              </thead>
              <tbody>
                {vitals.map((v, i) => (
                  <tr key={i}>
                    <td className="nowrap">{new Date(v.recorded_at).toLocaleString()}</td>
                    <td>{v.temperature_c ?? "—"}</td>
                    <td>{v.bp_systolic || v.bp_diastolic ? `${v.bp_systolic ?? "—"}/${v.bp_diastolic ?? "—"}` : "—"}</td>
                    <td>{v.heart_rate ?? "—"}</td>
                    <td>{v.spo2 ?? "—"}</td>
                    <td>{v.bmi ?? "—"}</td>
                    <td>{v.blood_sugar ?? "—"}</td>
                    <td>{v.is_abnormal ? <span className="badge high">Abnormal</span> : <span className="badge low">Normal</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
