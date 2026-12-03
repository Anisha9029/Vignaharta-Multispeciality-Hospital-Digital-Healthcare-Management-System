import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarCheck, CheckCircle2, ClipboardList, HeartPulse, Plus, User, Clock } from "lucide-react";
import { get, post } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatCard, StatusBadge, useToast } from "../../components/ui";
import { DoctorCard, type DoctorCardDoctor } from "../../components/DoctorCard";

interface Appt {
  appointment_id: string;
  slot_start: string;
  status: string;
  reason?: string;
  doctor_name?: string;
  doctor_id?: number;
  department?: string;
}

export function PatientDashboard() {
  const [appts, setAppts] = useState<Appt[]>([]);
  const [nurse, setNurse] = useState<any>(null);
  const [nextDoctor, setNextDoctor] = useState<DoctorCardDoctor | null>(null);
  const [loading, setLoading] = useState(true);
  const toast = useToast();

  const load = async () => {
    try {
      setAppts(await get<Appt[]>("/appointments/my"));
      setNurse(await get<any>("/patients/me/nurse-assignment"));
    } catch {
      toast("Could not load appointments", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const cancel = async (id: string) => {
    if (!confirm("Cancel this appointment?")) return;
    try {
      await post(`/appointments/${id}/status`, { status: "CANCELLED" });
      toast("Appointment cancelled", "success");
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Cancel failed", "error");
    }
  };

  const upcoming = appts
    .filter(
      (a) => ["PENDING", "CONFIRMED", "CHECKED_IN"].includes(a.status) && new Date(a.slot_start) > new Date(),
    )
    .slice()
    .sort((a, b) => new Date(a.slot_start).getTime() - new Date(b.slot_start).getTime());
  const upcomingIds = new Set(upcoming.map((a) => a.appointment_id));
  const past = appts.filter((a) => !upcomingIds.has(a.appointment_id));

  const nextAppointment = upcoming[0];
  useEffect(() => {
    let active = true;
    setNextDoctor(null);
    if (!nextAppointment?.doctor_id) return;
    get<DoctorCardDoctor>(`/doctors/${nextAppointment.doctor_id}`)
      .then((doctor) => active && setNextDoctor(doctor))
      .catch(() => active && setNextDoctor(null));
    return () => {
      active = false;
    };
  }, [nextAppointment?.doctor_id]);

  return (
    <div className="page-enter">
      <PageHeader
        title="My dashboard"
        sub="Your appointments, visits and care at a glance"
        actions={
          <Link className="btn btn-primary" to="/patient/book">
            <Plus size={16} aria-hidden /> Book appointment
          </Link>
        }
      />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Upcoming appointments" value={upcoming.length} icon={CalendarCheck} />
        <StatCard label="Total visits" value={appts.length} icon={ClipboardList} tone="info" />
        <StatCard
          label="Completed"
          value={appts.filter((a) => a.status === "COMPLETED").length}
          icon={CheckCircle2}
          tone="ok"
        />
        <StatCard label="Care instructions" value={2} sub="See records" icon={HeartPulse} tone="warn" />
      </div>

      <div className="card mb-4">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>My assigned nurse</h2>
        </div>
        {nurse ? (
          <div className="stack" style={{ gap: 6 }}>
            <div><b>{nurse.nurse_name}</b> {nurse.nurse_ref ? `(${nurse.nurse_ref})` : ""}</div>
            <div className="small muted">Date: {nurse.assignment_date ?? "—"} {nurse.start_time ? `· ${nurse.start_time}` : ""}{nurse.end_time ? `–${nurse.end_time}` : ""}</div>
            <div className="small">Shift: {nurse.shift ?? "—"} · Status: {nurse.status}</div>
            {nurse.notes && <div className="small">Care instructions: {nurse.notes}</div>}
          </div>
        ) : (
          <EmptyState title="No assigned nurse" body="You don't have an active nurse assignment right now." />
        )}
      </div>

      {nextDoctor && nextAppointment && (
        <div className="card mb-4">
          <div className="card-header">
            <h2 style={{ margin: 0 }}>Your next doctor</h2>
          </div>
          <DoctorCard
            doctor={nextDoctor}
            date={nextAppointment.slot_start.slice(0, 10)}
            compact
            hint={`Appointment ${new Date(nextAppointment.slot_start).toLocaleString()}`}
          />
        </div>
      )}

      <div className="card mb-4">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>Upcoming</h2>
        </div>
        {loading ? (
          <EmptyState title="No upcoming appointments" body="Book one to see a doctor." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Doctor</th>
                  <th>Department</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {upcoming.map((a) => (
                  <tr key={a.appointment_id}>
                    <td className="nowrap">{new Date(a.slot_start).toLocaleString()}</td>
                    <td>{a.doctor_name}</td>
                    <td>{a.department}</td>
                    <td>{a.reason}</td>
                    <td>
                      <StatusBadge status={a.status} />
                    </td>
                    <td>
                      <button className="btn btn-danger sm" onClick={() => cancel(a.appointment_id)}>
                        Cancel
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>Past visits</h2>
        </div>
        {past.length === 0 ? (
          <EmptyState title="No past visits yet" />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Doctor</th>
                  <th>Department</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {past.map((a) => (
                  <tr key={a.appointment_id}>
                    <td className="nowrap">{new Date(a.slot_start).toLocaleString()}</td>
                    <td>{a.doctor_name}</td>
                    <td>{a.department}</td>
                    <td>
                      <StatusBadge status={a.status} />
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
