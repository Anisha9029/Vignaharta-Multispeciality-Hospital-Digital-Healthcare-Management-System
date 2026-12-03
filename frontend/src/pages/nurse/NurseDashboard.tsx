import { useEffect, useState } from "react";
import type { ElementType } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Calendar, Filter, HeartPulse, Plus, RefreshCw, ShieldCheck, UserCheck, Users, Clock } from "lucide-react";
import { get, post } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatCard, StatusBadge, useToast } from "../../components/ui";

interface Assignment {
  id: number; patient_id: number; patient_ref?: string; patient_name?: string;
  nurse_id?: number; nurse_name?: string; doctor_id?: number;
  appointment_id?: number; appointment_ref?: string; assignment_date?: string;
  start_time?: string; end_time?: string; shift?: string; status: string;
  notes?: string; condition_status: string; condition_remarks?: string; assigned_at: string;
}
interface Vital {
  recorded_at: string; temperature_c?: number; bp_systolic?: number; bp_diastolic?: number;
  heart_rate?: number; spo2?: number; blood_sugar?: number; is_abnormal: boolean;
}
interface NurseScheduleEntry {
  id: number;
  weekday: number; // 0 = Monday
  shift: string;
  start_time: string;
  end_time: string;
  ward?: string | null;
  is_active: boolean;
  valid_from?: string | null;
  valid_until?: string | null;
}
interface MySchedule {
  nurse_id: string;
  full_name?: string;
  ward?: string | null;
  default_shift?: string | null;
  today: string;
  on_leave_today: boolean;
  schedules: NurseScheduleEntry[];
  leaves: unknown[];
}

const localDay = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
const crossesMidnight = (schedule: NurseScheduleEntry) => schedule.end_time <= schedule.start_time;

const isToday = (d: string | undefined) => {
  if (!d) return false;
  const assignment = new Date(d);
  const now = new Date();
  return assignment.getFullYear() === now.getFullYear() &&
    assignment.getMonth() === now.getMonth() &&
    assignment.getDate() === now.getDate();
};

export function NurseDashboard() {
  const [rows, setRows] = useState<Assignment[]>([]);
  const [vitalsByPatient, setVitalsByPatient] = useState<Record<number, Vital[]>>({});
  const [mySchedule, setMySchedule] = useState<MySchedule | null>(null);
  const [tab, setTab] = useState<"today" | "upcoming" | "previous">("today");
  const [loading, setLoading] = useState(true);
  const toast = useToast();
  const navigate = useNavigate();
  const load = async () => {
    setLoading(true);
    // Schedule is supplementary — never block ward assignments if it fails.
    void get<MySchedule>("/nurse/my-schedule").then(setMySchedule).catch(() => undefined);
    try {
      const rows = await get<Assignment[]>("/nurse/assignments");
      setRows(rows);
      // Fetch latest vitals for each assigned patient.
      const byPatient: Record<number, Vital[]> = {};
      await Promise.all(rows.map(async (r) => {
        try {
          const v = await get<Vital[]>(`/nurse/patients/${r.patient_id}/vitals`);
          byPatient[r.patient_id] = v;
        } catch { byPatient[r.patient_id] = []; }
      }));
      setVitalsByPatient(byPatient);
    } catch {
      toast("Could not load assignments", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const now = new Date();
  const todayStr = localDay(now);

  // Next scheduled shift: today's roster entry, otherwise the first upcoming one.
  const nextShift = (() => {
    const schedules = mySchedule?.schedules ?? [];
    if (schedules.length === 0) return null;
    const base = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    for (let offset = 0; offset <= 14; offset += 1) {
      const day = new Date(base);
      day.setDate(day.getDate() + offset);
      const iso = localDay(day);
      const weekday = (day.getDay() + 6) % 7; // backend uses 0 = Monday
      const previousIso = localDay(new Date(day.getFullYear(), day.getMonth(), day.getDate() - 1));
      const match = schedules.find((schedule) => {
        if (!schedule.is_active) return false;
        const valid = (!schedule.valid_from || iso >= schedule.valid_from)
          && (!schedule.valid_until || iso <= schedule.valid_until);
        const spill = crossesMidnight(schedule)
          && schedule.weekday === (weekday + 6) % 7
          && (!schedule.valid_from || previousIso >= schedule.valid_from)
          && (!schedule.valid_until || previousIso <= schedule.valid_until);
        return (schedule.weekday === weekday && valid) || spill;
      });
      if (match) return { date: iso, schedule: match };
    }
    return null;
  })();

  const todayRows = rows.filter((r) => r.assignment_date === todayStr || isToday(r.assignment_date));
  const upcomingRows = rows.filter(
    (r) => r.status === "Active" && r.assignment_date && r.assignment_date > todayStr,
  );
  const previousRows = rows.filter(
    (r) => r.status !== "Active" || (r.assignment_date && r.assignment_date < todayStr),
  );

  const latestVitals = (patientId: number) => {
    const v = vitalsByPatient[patientId];
    return v && v.length ? v[0] : null;
  };

  const currentRows = tab === "today" ? todayRows : tab === "upcoming" ? upcomingRows : previousRows;
  const recordVitals = (patientId: number, name: string) => {
    navigate(`/nurse/vitals?patient=${patientId}`);
  };

  const criticalCount = rows.filter((r) => r.condition_status === "Critical").length;
  type StatRow = { label: string; value: number; icon: ElementType; tone?: string };
  const statCards: StatRow[] = [
    { label: "Assigned patients", value: rows.length, icon: Users },
    { label: "Today", value: todayRows.length, icon: Calendar },
    { label: "Upcoming", value: upcomingRows.length, icon: Clock },
    { label: "Critical", value: criticalCount, icon: ShieldCheck, tone: criticalCount > 0 ? "danger" : "ok" },
  ];

  return (
    <div className="page-enter">
      <PageHeader
        title="Ward assignments"
        sub="Patients assigned to your care"
        actions={
          <>
            <button className="btn btn-secondary sm" onClick={load}>
              <RefreshCw size={14} aria-hidden /> Refresh
            </button>
            <Link className="btn btn-primary sm" to="/nurse/vitals">
              <Plus size={14} aria-hidden /> Record vitals
            </Link>
          </>
        }
      />

      {mySchedule && (
        <div className={`banner ${mySchedule.on_leave_today ? "warn" : "info"} mb-4`} role="status">
          <Calendar size={16} className="b-ico" aria-hidden />
          <div style={{ minWidth: 0 }}>
            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <strong>{mySchedule.full_name ?? mySchedule.nurse_id}</strong>
              <StatusBadge status={mySchedule.on_leave_today ? "On leave" : "On duty"} />
            </div>
            <div className="small mt-4">
              {mySchedule.today} · Shift: {mySchedule.default_shift ?? nextShift?.schedule.shift ?? "—"} · Ward:{" "}
              {mySchedule.ward ?? nextShift?.schedule.ward ?? "—"}
            </div>
            <div className="small">
              Next scheduled shift:{" "}
              {nextShift
                ? `${nextShift.date} · ${nextShift.schedule.shift} ${nextShift.schedule.start_time}–${nextShift.schedule.end_time}${nextShift.schedule.ward ? ` · ${nextShift.schedule.ward}` : ""}`
                : "None in the next 14 days"}
            </div>
          </div>
        </div>
      )}

      <div className="grid cols-4 mb-4 stagger">
        {statCards.map(({ label, value, icon: Icon, tone = "brand" }) => (
          <div key={label} className="card stat-card">
            <div className={`ico-chip ${tone}`} aria-hidden><Icon size={22} strokeWidth={2} /></div>
            <div className="body"><span className="label">{label}</span><span className="value">{value}</span></div>
          </div>
        ))}
      </div>

      <div className="grid cols-3 mb-4">
        {(["today", "upcoming", "previous"] as const).map((t) => (
          <button
            key={t}
            className={`btn ${tab === t ? "btn-primary" : "btn-secondary"} sm`}
            onClick={() => setTab(t)}
          >
            {t === "today" ? "Today" : t === "upcoming" ? "Upcoming" : "Previous"}
          </button>
        ))}
      </div>

      <div className="card">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>
            {tab === "today" ? "Today's patients" : tab === "upcoming" ? "Upcoming assignments" : "Previous assignments"}
          </h2>
        </div>
        {currentRows.length === 0 ? (
          <EmptyState title="No assignments" body="Use Refresh to reload." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Patient</th><th>Date / time</th><th>Shift</th><th>Care episode</th>
                  <th>Status</th><th>Latest vitals</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                {currentRows.map((r) => {
                  const v = latestVitals(r.patient_id);
                  return (
                    <tr key={r.id}>
                      <td><Link to={`/nurse/patient/${r.patient_id}`}>{r.patient_name}</Link> <span className="muted small">({r.patient_ref})</span></td>
                      <td className="nowrap">
                        {r.assignment_date ? new Date(r.assignment_date).toLocaleDateString() : "—"}
                        {r.start_time && <span className="muted small"> {r.start_time}</span>}
                      </td>
                      <td>{r.shift ?? "—"}</td>
                      <td>{r.appointment_ref ?? "—"}</td>
                      <td><StatusBadge status={r.status} /></td>
                      <td>
                        {v ? (
                          <>
                            {v.temperature_c != null ? `T ${v.temperature_c}°C` : "—"}
                            {v.bp_systolic != null ? ` • BP ${v.bp_systolic}/${v.bp_diastolic}` : ""}
                            {v.heart_rate != null ? ` • HR ${v.heart_rate}` : ""}
                            {v.spo2 != null ? ` • SpO₂ ${v.spo2}%` : ""}
                            {v.blood_sugar != null ? ` • Sugar ${v.blood_sugar}` : ""}
                            {v.is_abnormal && <span className="badge high" style={{ marginLeft: 6 }}>Abnormal</span>}
                          </>
                        ) : <span className="muted small">—</span>}
                      </td>
                      <td className="nowrap">
                        <button className="btn btn-secondary sm" style={{ marginRight: 6 }} onClick={() => navigate(`/nurse/patient/${r.patient_id}`)}>View</button>
                        <button className="btn btn-primary sm" onClick={() => recordVitals(r.patient_id, r.patient_name ?? "")}>
                          Record vitals
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}