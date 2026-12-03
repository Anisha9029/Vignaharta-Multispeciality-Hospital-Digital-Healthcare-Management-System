import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  ChevronRight,
  RefreshCw,
  Search,
  Stethoscope,
  Users,
} from "lucide-react";
import { get } from "../../lib/api";
import {
  EmptyState,
  PageHeader,
  Spinner,
  StatCard,
  StatusBadge,
  useToast,
} from "../../components/ui";

interface PatientRow {
  patient_id: number;
  patient_ref: string;
  name: string;
  gender?: string | null;
  blood_group?: string | null;
  allergies?: string | null;
  chronic_conditions?: string | null;
  last_visit?: string | null;
  last_appointment_date?: string | null;
  consultation_date?: string | null;
  consultation_status?: string | null;
  latest_diagnosis?: string | null;
  latest_observations?: string | null;
  follow_up_date?: string | null;
  next_appointment?: string | null;
  appointment_count: number;
  consultation_count: number;
  latest_vitals_at?: string | null;
  latest_vitals_abnormal: boolean;
  abnormal_vitals_count: number;
  nurses: { id: number; nurse_id: string; name?: string | null }[];
  pending_care_records: number;
}

const dateLabel = (value?: string | null) =>
  value ? new Date(value).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "—";

export function MyPatients() {
  const [rows, setRows] = useState<PatientRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [onlyAbnormal, setOnlyAbnormal] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();

  const load = async () => {
    setLoading(true);
    try {
      setRows(await get<PatientRow[]>("/doctors/me/patients"));
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load your patients", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return rows.filter((r) => {
      if (onlyAbnormal && !(r.latest_vitals_abnormal || r.abnormal_vitals_count > 0)) return false;
      if (!needle) return true;
      return (
        r.name.toLowerCase().includes(needle) ||
        r.patient_ref.toLowerCase().includes(needle)
      );
    });
  }, [rows, query, onlyAbnormal]);

  const abnormalPatients = rows.filter((r) => r.latest_vitals_abnormal).length;
  const pendingCare = rows.reduce((sum, r) => sum + r.pending_care_records, 0);

  return (
    <div className="page-enter">
      <PageHeader
        title="My patients"
        sub="Every patient you have treated or been assigned — with live vital monitoring"
        actions={
          <button className="btn btn-secondary" onClick={() => void load()} disabled={loading}>
            <RefreshCw size={16} aria-hidden /> Refresh
          </button>
        }
      />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Patients" value={rows.length} icon={Users} />
        <StatCard
          label="Abnormal latest vitals"
          value={abnormalPatients}
          icon={AlertTriangle}
          tone={abnormalPatients > 0 ? "danger" : "ok"}
        />
        <StatCard label="Pending nursing care" value={pendingCare} icon={Stethoscope} tone={pendingCare > 0 ? "warn" : "ok"} />
        <StatCard
          label="Consultations"
          value={rows.reduce((sum, r) => sum + r.consultation_count, 0)}
        />
      </div>

      <div className="card mb-4">
        <div className="row" style={{ gap: 12, flexWrap: "wrap" }}>
          <div className="row" style={{ gap: 8, flex: 1, minWidth: 220 }}>
            <Search size={16} aria-hidden />
            <input
              aria-label="Search patients"
              placeholder="Search by name or patient ID"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{ flex: 1, padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}
            />
          </div>
          <label className="row" style={{ gap: 8, alignItems: "center" }}>
            <input
              type="checkbox"
              checked={onlyAbnormal}
              onChange={(e) => setOnlyAbnormal(e.target.checked)}
            />
            <span className="small">Only patients with abnormal vitals</span>
          </label>
        </div>
      </div>

      {loading ? (
        <Spinner label="Loading your patients…" />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No patients to show"
          body={
            rows.length === 0
              ? "Patients appear here after an appointment, consultation or care assignment. If you expect patients and see none, check that you are signed in as the treating doctor."
              : "No patient matches the current filter."
          }
        />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Patient</th>
                  <th>Latest consultation</th>
                  <th>Appointment / follow-up</th>
                  <th>Latest vitals</th>
                  <th>Nursing</th>
                  <th aria-label="Open" />
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr key={r.patient_id} className="clickable" onClick={() => navigate(`/doctor/patients/${r.patient_id}`)}>
                    <td>
                      <strong>{r.name}</strong>
                      <div className="muted small">{r.patient_ref}{r.gender ? ` ? ${r.gender}` : ""} ? {r.consultation_count} consult.</div>
                      {r.blood_group && <div className="muted small">Blood: {r.blood_group}</div>}
                      {r.allergies && <div className="muted small">Allergies: {r.allergies}</div>}
                    </td>
                    <td className="small">
                      <div><b>{dateLabel(r.consultation_date || r.last_visit)}</b> {r.consultation_status ? <StatusBadge status={r.consultation_status} /> : null}</div>
                      <div className="muted">Dx: {r.latest_diagnosis || "?"}</div>
                      <div className="muted">Obs: {r.latest_observations || "?"}</div>
                    </td>
                    <td className="small nowrap">
                      <div>Appt: {dateLabel(r.last_appointment_date)}</div>
                      <div>Next: {dateLabel(r.next_appointment)}</div>
                      <div>Follow-up: {dateLabel(r.follow_up_date)}</div>
                    </td>
                    <td className="nowrap">
                      {r.latest_vitals_at ? (
                        <span className={r.latest_vitals_abnormal ? "badge high" : "badge low"}>
                          {r.latest_vitals_abnormal ? "Abnormal" : "Normal"}
                        </span>
                      ) : <span className="muted small">No readings</span>}
                      {r.abnormal_vitals_count > 0 && <div className="muted small">{r.abnormal_vitals_count} flagged to date</div>}
                    </td>
                    <td className="small">
                      {r.nurses.length > 0 ? r.nurses.map((n) => <div key={n.id}>{n.name ?? n.nurse_id}</div>) : <span className="muted">Unassigned</span>}
                      {r.pending_care_records > 0 && <StatusBadge status={`${r.pending_care_records} pending`} />}
                    </td>
                    <td><ChevronRight size={16} aria-hidden /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
