import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarClock, CheckCircle2, RefreshCw, Users, UserCheck, Stethoscope, UserPlus } from "lucide-react";
import { get, post } from "../../lib/api";
import { EmptyState, PageHeader, StatCard, StatusBadge, useToast } from "../../components/ui";
import { AssignNurseModal } from "../../components/AssignNurseModal";

interface Row {
  appointment_id: string;
  patient_id?: number;
  patient_name?: string;
  slot_start: string;
  status: string;
  reason?: string;
  is_follow_up: boolean;
  doctor_name?: string;
  department?: string;
}

interface StaffSchedule {
  role: string;
  staff_id: string;
  leaves: { start_date: string; end_date: string; reason?: string; is_active: boolean }[];
  holidays: { name: string; holiday_date: string; description?: string; is_active: boolean }[];
}

const TABS = ["pending", "upcoming", "today", "history"] as const;
type Tab = (typeof TABS)[number];

export function DoctorDashboard() {
  const [rows, setRows] = useState<Row[]>([]);
  const [schedule, setSchedule] = useState<StaffSchedule | null>(null);
  const [tab, setTab] = useState<Tab>("pending");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [nurseModal, setNurseModal] = useState<{ appointmentId: string; patientId: number; patientName: string } | null>(null);
  const toast = useToast();
  const navigate = useNavigate();

  const load = () =>
    get<Row[]>("/appointments/my")
      .then(setRows)
      .catch(() => toast("Could not load appointments", "error"));

  const loadSchedule = () =>
    get<StaffSchedule>("/staff/my-schedule")
      .then(setSchedule)
      .catch(() => toast("Could not load your leave and holidays", "error"));

  useEffect(() => {
    load();
    loadSchedule();
  }, []);

  const isToday = (iso: string) => {
    const d = new Date(iso);
    const now = new Date();
    return (
      d.getFullYear() === now.getFullYear() &&
      d.getMonth() === now.getMonth() &&
      d.getDate() === now.getDate()
    );
  };

  const pending = rows
    .filter((r) => r.status === "PENDING")
    .sort((a, b) => new Date(a.slot_start).getTime() - new Date(b.slot_start).getTime());
  const upcoming = rows
    .filter((r) => r.status === "CONFIRMED" || r.status === "CHECKED_IN")
    .sort((a, b) => new Date(a.slot_start).getTime() - new Date(b.slot_start).getTime());
  const todayRows = rows
    .filter((r) => isToday(r.slot_start) && r.status !== "CANCELLED" && r.status !== "NO_SHOW")
    .sort((a, b) => new Date(a.slot_start).getTime() - new Date(b.slot_start).getTime());
  const history = rows
    .filter((r) => ["COMPLETED", "CANCELLED", "NO_SHOW", "IN_CONSULTATION"].includes(r.status))
    .sort((a, b) => new Date(b.slot_start).getTime() - new Date(a.slot_start).getTime());

  const updateStatus = async (row: Row, next: string, confirmMsg?: string) => {
    if (confirmMsg && !window.confirm(confirmMsg)) return;
    setBusyId(row.appointment_id);
    try {
      await post(`/appointments/${row.appointment_id}/status`, { status: next });
      toast(`Appointment ${next.toLowerCase().replace("_", " ")}`, "success");
      await load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Update failed", "error");
    } finally {
      setBusyId(null);
    }
  };

  const openConsult = (row: Row) => navigate(`/doctor/consult/${row.appointment_id}`);

  const currentRows =
    tab === "pending" ? pending : tab === "upcoming" ? upcoming : tab === "today" ? todayRows : history;

  return (
    <div className="page-enter">
      <PageHeader
        title="Appointments"
        sub="Manage pending requests, upcoming visits, today's queue and history"
        actions={
          <button className="btn btn-secondary" onClick={load}>
            <RefreshCw size={15} aria-hidden /> Refresh
          </button>
        }
      />
      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Pending requests" value={pending.length} icon={CalendarClock} tone="warn" />
        <StatCard label="Upcoming" value={upcoming.length} icon={UserCheck} tone="info" />
        <StatCard label="Today" value={todayRows.length} icon={Users} />
        <StatCard label="History" value={history.length} icon={CheckCircle2} tone="ok" />
      </div>
      <div className="card">
        <div className="card-header" style={{ gap: 8, flexWrap: "wrap" }}>
          {TABS.map((t) => (
            <button
              key={t}
              className={`btn ${tab === t ? "btn-primary" : "btn-secondary"} sm`}
              onClick={() => setTab(t)}
            >
              {t === "pending"
                ? "Pending requests"
                : t === "upcoming"
                ? "Upcoming"
                : t === "today"
                ? "Today's queue"
                : "History"}
            </button>
          ))}
        </div>

        {currentRows.length === 0 ? (
          <EmptyState
            title={
              tab === "pending"
                ? "No pending requests"
                : tab === "upcoming"
                ? "No upcoming appointments"
                : tab === "today"
                ? "No appointments today"
                : "No history yet"
            }
            body="Use Refresh to reload."
          />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Date / Time</th>
                  <th>Patient</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {currentRows.map((r) => (
                  <tr key={r.appointment_id}>
                    <td className="nowrap">
                      {new Date(r.slot_start).toLocaleString([], {
                        year: "numeric",
                        month: "short",
                        day: "2-digit",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </td>
                    <td>{r.patient_name}</td>
                    <td>{r.reason}</td>
                    <td>
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="nowrap">
                      {r.status === "PENDING" && (
                        <>
                          <button
                            className="btn btn-primary sm"
                            disabled={busyId === r.appointment_id}
                            onClick={() => updateStatus(r, "CONFIRMED")}
                          >
                            Confirm
                          </button>
                          <button
                            className="btn btn-danger sm"
                            style={{ marginLeft: 6 }}
                            disabled={busyId === r.appointment_id}
                            onClick={() =>
                              updateStatus(r, "CANCELLED", "Reject this appointment?")
                            }
                          >
                            Reject
                          </button>
                        </>
                      )}
                      {r.status === "CONFIRMED" && (
                        <button
                          className="btn btn-primary sm"
                          disabled={busyId === r.appointment_id}
                          onClick={() => updateStatus(r, "CHECKED_IN")}
                        >
                          Check in
                        </button>
                      )}
                      {r.status === "CHECKED_IN" && (
                        <button
                          className="btn btn-primary sm"
                          onClick={() => updateStatus(r, "IN_CONSULTATION")}
                        >
                          Start
                        </button>
                      )}
                      {r.status === "IN_CONSULTATION" && (
                        <button className="btn btn-secondary sm" onClick={() => openConsult(r)}>
                          Open
                        </button>
                      )}
                      {(r.status === "CONFIRMED" || r.status === "CHECKED_IN" || r.status === "IN_CONSULTATION") && r.patient_id && (
                        <button
                          className="btn btn-secondary sm"
                          style={{ marginLeft: 6 }}
                          onClick={() => setNurseModal({ appointmentId: r.appointment_id, patientId: r.patient_id!, patientName: r.patient_name ?? "Patient" })}
                        >
                          <UserPlus size={13} /> Assign nurse
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card mt-4">
        <div className="card-header" style={{ gap: 8, flexWrap: "wrap" }}>
          <h2 style={{ margin: 0 }}>My leave &amp; hospital holidays</h2>
          <button className="btn btn-secondary sm" onClick={loadSchedule}>
            <RefreshCw size={14} aria-hidden /> Refresh
          </button>
        </div>
        {!schedule ? (
          <p className="muted small">Loading your schedule…</p>
        ) : (
          <div className="grid cols-2 mt-4">
            <div>
              <strong className="small">My leave ({schedule.staff_id})</strong>
              {schedule.leaves.length === 0 ? (
                <p className="muted small">No leave recorded.</p>
              ) : (
                <div className="table-wrap mt-2">
                  <table className="data">
                    <thead>
                      <tr><th>From</th><th>To</th><th>Reason</th><th>Status</th></tr>
                    </thead>
                    <tbody>
                      {schedule.leaves.map((leave) => (
                        <tr key={`${leave.start_date}-${leave.end_date}`}>
                          <td className="nowrap">{leave.start_date}</td>
                          <td className="nowrap">{leave.end_date}</td>
                          <td>{leave.reason || "—"}</td>
                          <td>{leave.is_active ? "Active" : "History"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
            <div>
              <strong className="small">Hospital holidays</strong>
              {schedule.holidays.length === 0 ? (
                <p className="muted small">No holidays recorded.</p>
              ) : (
                <div className="table-wrap mt-2">
                  <table className="data">
                    <thead>
                      <tr><th>Date</th><th>Name</th><th>Status</th></tr>
                    </thead>
                    <tbody>
                      {schedule.holidays.map((holiday) => (
                        <tr key={`${holiday.holiday_date}-${holiday.name}`}>
                          <td className="nowrap">{holiday.holiday_date}</td>
                          <td>{holiday.name}</td>
                          <td>{holiday.is_active ? "Active" : "Inactive"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {nurseModal && (
        <AssignNurseModal
          patientId={nurseModal.patientId}
          patientName={nurseModal.patientName}
          appointmentId={nurseModal.appointmentId}
          onClose={() => setNurseModal(null)}
          onSaved={() => { load(); setNurseModal(null); }}
        />
      )}
    </div>
  );
}

