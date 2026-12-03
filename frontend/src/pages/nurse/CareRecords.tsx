import { useEffect, useState } from "react";
import { CheckCircle2, ClipboardPlus, FileDown, RefreshCw } from "lucide-react";
import { download, get, post } from "../../lib/api";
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

interface Assignment {
  patient_id: number;
  patient_name?: string;
  patient_ref?: string;
}

interface CareRecord {
  id: number;
  patient_id: number;
  nurse_id: number;
  nurse_name?: string | null;
  care_details: string;
  notes?: string | null;
  status: "PENDING" | "COMPLETED" | string;
  created_at: string;
  completed_at?: string | null;
}

export function CareRecords() {
  const [patients, setPatients] = useState<Assignment[]>([]);
  const [patientId, setPatientId] = useState<number | null>(null);
  const [records, setRecords] = useState<CareRecord[]>([]);
  const [careDetails, setCareDetails] = useState("");
  const [notes, setNotes] = useState("");
  const [status, setStatus] = useState<"PENDING" | "COMPLETED">("PENDING");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const toast = useToast();

  const loadPatients = async () => {
    try {
      const rows = await get<Assignment[]>("/nurse/assignments");
      setPatients(rows);
      if (!patientId && rows[0]) setPatientId(rows[0].patient_id);
    } catch {
      toast("Could not load assigned patients", "error");
    } finally {
      setLoading(false);
    }
  };

  const loadRecords = async (pid: number) => {
    try {
      setRecords(await get<CareRecord[]>(`/nurse/patients/${pid}/care-records`));
    } catch {
      setRecords([]);
    }
  };

  useEffect(() => {
    void loadPatients();
  }, []);

  useEffect(() => {
    if (patientId) void loadRecords(patientId);
  }, [patientId]);

  const submit = async () => {
    if (!patientId || !careDetails.trim()) return;
    setBusy(true);
    try {
      await post("/nurse/care-records", {
        patient_id: patientId,
        care_details: careDetails.trim(),
        notes: notes.trim() || null,
        status,
      });
      toast("Care record created", "success");
      setCareDetails("");
      setNotes("");
      setStatus("PENDING");
      await loadRecords(patientId);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create care record", "error");
    } finally {
      setBusy(false);
    }
  };

  const complete = async (record: CareRecord) => {
    setBusy(true);
    try {
      await post(`/nurse/care-records/${record.id}/complete`, {});
      toast("Care record completed", "success");
      if (patientId) await loadRecords(patientId);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not complete record", "error");
    } finally {
      setBusy(false);
    }
  };

  const savePdf = async () => {
    if (!patientId) return;
    setDownloading(true);
    try {
      await download(`/nurse/patients/${patientId}/care-records/pdf`, `nursing-care-${patientId}.pdf`);
      toast("Download started", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "error");
    } finally {
      setDownloading(false);
    }
  };

  const pending = records.filter((r) => r.status === "PENDING").length;
  const completed = records.filter((r) => r.status === "COMPLETED").length;

  return (
    <div className="page-enter">
      <PageHeader
        title="Nursing care records"
        sub="Tasks and care you deliver for your assigned patients"
        actions={
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <button className="btn btn-secondary sm" onClick={() => patientId && void loadRecords(patientId)}>
              <RefreshCw size={14} aria-hidden /> Refresh
            </button>
            <button className="btn btn-secondary sm" disabled={!patientId || downloading} onClick={() => void savePdf()}>
              <FileDown size={14} aria-hidden /> {downloading ? "Preparing…" : "Care report PDF"}
            </button>
          </div>
        }
      />

      <div className="card mb-4" style={{ maxWidth: 760 }}>
        <Field label="Assigned patient">
          <select
            value={patientId ?? ""}
            onChange={(e) => setPatientId(Number(e.target.value) || null)}
          >
            {patients.length === 0 && <option value="">No assigned patients</option>}
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                {p.patient_name} {p.patient_ref ? `(${p.patient_ref})` : ""}
              </option>
            ))}
          </select>
        </Field>

        <div className="grid cols-4 mb-4">
          <StatCard label="Records" value={records.length} />
          <StatCard label="Pending" value={pending} tone={pending > 0 ? "warn" : "ok"} />
          <StatCard label="Completed" value={completed} tone="ok" />
          <StatCard label="Patients" value={patients.length} />
        </div>

        <SectionTitle>
          <ClipboardPlus size={16} style={{ marginRight: 6, verticalAlign: -3 }} aria-hidden />
          Log care delivered
        </SectionTitle>
        <Field label="Care details">
          <textarea
            rows={3}
            value={careDetails}
            onChange={(e) => setCareDetails(e.target.value)}
            placeholder="e.g. Assisted with oral medication; monitored BP after dose"
          />
        </Field>
        <div className="grid cols-2">
          <Field label="Notes (optional)">
            <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Patient response, observations" />
          </Field>
          <Field label="Initial status">
            <select value={status} onChange={(e) => setStatus(e.target.value as "PENDING" | "COMPLETED")}>
              <option value="PENDING">PENDING — task still in progress</option>
              <option value="COMPLETED">COMPLETED — already done</option>
            </select>
          </Field>
        </div>
        <button className="btn btn-primary" disabled={!patientId || !careDetails.trim() || busy} onClick={() => void submit()}>
          {busy ? "Saving…" : "Add care record"}
        </button>
      </div>

      <div className="card">
        <SectionTitle>Care history</SectionTitle>
        {loading ? (
          <Spinner label="Loading care records…" />
        ) : records.length === 0 ? (
          <EmptyState title="No care records yet" body="Add the first care entry above. Records appear here with PENDING/COMPLETED status." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Created</th>
                  <th>Nurse</th>
                  <th>Care details</th>
                  <th>Notes</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id}>
                    <td className="nowrap">{new Date(r.created_at).toLocaleString()}</td>
                    <td>{r.nurse_name ?? "—"}</td>
                    <td>{r.care_details}</td>
                    <td className="small">{r.notes ?? "—"}</td>
                    <td>
                      <StatusBadge status={r.status} />
                      {r.completed_at && (
                        <div className="muted small">{new Date(r.completed_at).toLocaleString()}</div>
                      )}
                    </td>
                    <td>
                      {r.status === "PENDING" ? (
                        <button className="btn btn-secondary sm" disabled={busy} onClick={() => void complete(r)}>
                          <CheckCircle2 size={14} aria-hidden /> Complete
                        </button>
                      ) : (
                        <span className="muted small">Done</span>
                      )}
                    </td>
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
