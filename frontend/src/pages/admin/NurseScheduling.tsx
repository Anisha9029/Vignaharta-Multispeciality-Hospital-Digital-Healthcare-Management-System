import { useEffect, useState } from "react";
import { Calendar, Filter, History, Plus, RefreshCw, Trash2, User, UserPlus, Edit2 } from "lucide-react";
import { get, post, del, put, RequestError } from "../../lib/api";
import { EmptyState, Field, Modal, PageHeader, SectionTitle, Spinner, StatusBadge, useToast } from "../../components/ui";

interface Nurse { id: number; nurse_id: string; full_name: string; username: string; ward?: string; shift?: string; is_active: boolean }
interface Patient { id: number; patient_id: string; full_name: string; gender?: string; blood_group?: string; is_active: boolean }
interface Appointment { id: number; appointment_id: string; patient_id: number; patient_name: string; doctor_name?: string; slot_start: string; status: string; reason?: string }
interface Assignment {
  id: number; patient_id: number; patient_ref?: string; patient_name?: string;
  nurse_id?: number; nurse_ref?: string; nurse_name?: string; doctor_id?: number;
  appointment_id?: number; appointment_ref?: string; assignment_date?: string;
  start_time?: string; end_time?: string; shift?: string; status: string;
  notes?: string; condition_status: string; condition_remarks?: string; assigned_at: string;
}

const SHIFTS = ["Morning", "Afternoon", "Evening", "Night"] as const;
const ROSTER_SHIFTS = ["MORNING", "EVENING", "NIGHT"] as const;
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

interface NurseSchedule {
  id: number;
  nurse_id: number;
  weekday: number;
  shift: string;
  start_time: string;
  end_time: string;
  ward?: string | null;
  break_start?: string | null;
  break_end?: string | null;
  max_patients: number;
  is_active: boolean;
  valid_from?: string | null;
  valid_until?: string | null;
}
interface NurseLeave {
  id: number;
  nurse_id: number;
  start_date: string;
  end_date: string;
  reason?: string | null;
}
interface EligibleNurse {
  id: number;
  nurse_id?: string;
  full_name: string;
  ward?: string | null;
  shift?: string;
  start_time?: string;
  end_time?: string;
  max_patients?: number;
  current_workload?: number;
}
interface AuditEntry {
  id: number;
  action: string;
  entity: string;
  entity_id: string;
  detail?: string | null;
  created_at: string;
  user_role?: string;
}

interface RosterForm {
  nurse_id: string;
  weekday: string;
  shift: string;
  start_time: string;
  end_time: string;
  ward: string;
  break_start: string;
  break_end: string;
  max_patients: string;
  valid_from: string;
  valid_until: string;
  is_active: boolean;
}
interface LeaveForm {
  nurse_id: string;
  start_date: string;
  end_date: string;
  reason: string;
}

const emptyRosterForm = (): RosterForm => ({
  nurse_id: "", weekday: "0", shift: "MORNING", start_time: "06:00", end_time: "14:00",
  ward: "", break_start: "", break_end: "", max_patients: "5", valid_from: "", valid_until: "", is_active: true,
});
const emptyLeaveForm = (): LeaveForm => ({ nurse_id: "", start_date: "", end_date: "", reason: "" });
const errorMessage = (error: unknown, fallback: string) =>
  error instanceof RequestError ? error.message : error instanceof Error ? error.message : fallback;

export function NurseScheduling() {
  const [nurses, setNurses] = useState<Nurse[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [tab, setTab] = useState<"assignments" | "roster" | "history">("assignments");
  const [roster, setRoster] = useState<NurseSchedule[]>([]);
  const [nurseLeaves, setNurseLeaves] = useState<NurseLeave[]>([]);
  const [rosterForm, setRosterForm] = useState<RosterForm>(emptyRosterForm);
  const [leaveForm, setLeaveForm] = useState<LeaveForm>(emptyLeaveForm);
  const [eligible, setEligible] = useState<EligibleNurse[]>([]);
  const [eligibilityChecked, setEligibilityChecked] = useState(false);
  const [history, setHistory] = useState<AuditEntry[]>([]);
  const [editRosterId, setEditRosterId] = useState<number | null>(null);
  const [filterRosterNurse, setFilterRosterNurse] = useState("");
  const [filterRosterShift, setFilterRosterShift] = useState("");
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const toast = useToast();
  const [filterNurse, setFilterNurse] = useState("");
  const [filterPatient, setFilterPatient] = useState("");
  const [filterDate, setFilterDate] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [form, setForm] = useState({
    patient_id: "", nurse_id: "", appointment_id: "", assignment_date: "",
    start_time: "", end_time: "", shift: "Morning", notes: "", status: "Active",
  });
  const load = () => {
    setLoading(true);
    Promise.all([
      get<Nurse[]>("/admin/nurses"),
      get<Patient[]>("/admin/patients"),
      get<Appointment[]>("/admin/appointments"),
      get<Assignment[]>("/admin/nurse-assignments"),
    ]).then(([n, p, a, as]) => {
      setNurses(n); setPatients(p); setAppointments(a); setAssignments(as);
    }).catch(() => toast("Could not load scheduling data", "error"))
      .finally(() => setLoading(false));
    get<NurseSchedule[]>("/admin/nurse-schedules")
      .then(setRoster)
      .catch(() => toast("Could not load nurse roster", "error"));
    get<NurseLeave[]>("/admin/nurse-leaves")
      .then(setNurseLeaves)
      .catch(() => toast("Could not load nurse leave records", "error"));
  };

  useEffect(() => { load(); }, []);

  // Optional eligibility lookup: surfaces a hint only, never blocks assignment.
  useEffect(() => {
    if (!open || !form.assignment_date || !form.start_time || !form.end_time) {
      setEligible([]);
      setEligibilityChecked(false);
      return;
    }
    setEligibilityChecked(false);
    let active = true;
    const start = `${form.assignment_date}T${form.start_time}`;
    const end = `${form.assignment_date}T${form.end_time}`;
    get<EligibleNurse[]>(
      `/admin/nurse-eligibility?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`,
    )
      .then((list) => { if (active) { setEligible(list ?? []); setEligibilityChecked(true); } })
      .catch(() => { if (active) { setEligible([]); setEligibilityChecked(true); } });
    return () => { active = false; };
  }, [open, form.assignment_date, form.start_time, form.end_time]);

  useEffect(() => {
    if (tab !== "history") return;
    let active = true;
    get<{ logs: AuditEntry[] }>(
      "/admin/audit-logs?entity=nurse_schedule,nurse_leave,patient_assignment",
    )
      .then((data) => active && setHistory(data.logs ?? []))
      .catch((error) => {
        if (active) toast(errorMessage(error, "Could not load audit history"), "error");
      });
    return () => { active = false; };
  }, [tab, toast]);

  const filtered = assignments.filter((a) => {
    if (filterNurse && a.nurse_name?.toLowerCase().includes(filterNurse.toLowerCase()) === false) return false;
    if (filterPatient && a.patient_name?.toLowerCase().includes(filterPatient.toLowerCase()) === false) return false;
    if (filterDate && a.assignment_date !== filterDate) return false;
    if (filterStatus && a.status !== filterStatus) return false;
    return true;
  });
  const visibleRoster = roster.filter((r) =>
    (!filterRosterNurse || String(r.nurse_id) === filterRosterNurse) &&
    (!filterRosterShift || r.shift === filterRosterShift),
  );
  const save = async () => {
    if (form.assignment_date && form.start_time && form.end_time) {
      if (!eligibilityChecked) {
        toast("Checking nurse eligibility — please try again in a moment", "error");
        return;
      }
      if (!eligible.some((n) => String(n.id) === String(form.nurse_id))) {
        toast("The selected nurse is not eligible for this date and time (roster, leave or workload)", "error");
        return;
      }
    }
    const body: any = {
      patient_id: Number(form.patient_id),
      nurse_id: Number(form.nurse_id),
      assignment_date: form.assignment_date || undefined,
      start_time: form.start_time || undefined,
      end_time: form.end_time || undefined,
      shift: form.shift || undefined,
      notes: form.notes || undefined,
    };
    if (form.appointment_id) body.appointment_id = Number(form.appointment_id);
    try {
      await post("/admin/nurse-assignments", body);
      toast("Assignment created", "success");
      setOpen(false);
      setForm({ patient_id: "", nurse_id: "", appointment_id: "", assignment_date: "", start_time: "", end_time: "", shift: "Morning", notes: "", status: "Active" });
      load();
    } catch (err) {
      toast(errorMessage(err, "Create failed"), "error");
    }
  };

  const update = async () => {
    if (!editId) return;
    const body: any = {};
    if (form.nurse_id) body.nurse_id = Number(form.nurse_id);
    if (form.appointment_id) body.appointment_id = Number(form.appointment_id);
    if (form.assignment_date) body.assignment_date = form.assignment_date;
    if (form.start_time) body.start_time = form.start_time;
    if (form.end_time) body.end_time = form.end_time;
    if (form.shift) body.shift = form.shift;
    body.status = form.status;
    if (form.notes !== undefined) body.notes = form.notes;
    try {
      await put(`/admin/nurse-assignments/${editId}`, body);
      toast("Assignment updated", "success");
      setEditOpen(false);
      setEditId(null);
      load();
    } catch (err) {
      toast(errorMessage(err, "Update failed"), "error");
    }
  };

  const cancelAssignment = async (id: number) => {
    if (!window.confirm("Cancel this assignment?")) return;
    try {
      await del(`/admin/nurse-assignments/${id}`);
      toast("Assignment cancelled", "success");
      load();
    } catch (err) {
      toast(errorMessage(err, "Cancel failed"), "error");
    }
  };
  const editRoster = (row: NurseSchedule) => {
    setEditRosterId(row.id);
    setRosterForm({
      nurse_id: String(row.nurse_id),
      weekday: String(row.weekday),
      shift: row.shift,
      start_time: row.start_time,
      end_time: row.end_time,
      ward: row.ward ?? "",
      break_start: row.break_start ?? "",
      break_end: row.break_end ?? "",
      max_patients: String(row.max_patients),
      valid_from: row.valid_from ?? "",
      valid_until: row.valid_until ?? "",
      is_active: row.is_active,
    });
  };

  const saveRoster = async () => {
    if (!rosterForm.nurse_id) return;
    const body = {
      nurse_id: Number(rosterForm.nurse_id),
      weekday: Number(rosterForm.weekday),
      shift: rosterForm.shift,
      start_time: rosterForm.start_time,
      end_time: rosterForm.end_time,
      ward: rosterForm.ward || null,
      break_start: rosterForm.break_start || null,
      break_end: rosterForm.break_end || null,
      max_patients: Number(rosterForm.max_patients),
      valid_from: rosterForm.valid_from || null,
      valid_until: rosterForm.valid_until || null,
      is_active: rosterForm.is_active,
    };
    try {
      if (editRosterId) {
        await put(`/admin/nurse-schedules/${editRosterId}`, body);
        toast("Roster shift updated", "success");
      } else {
        await post("/admin/nurse-schedules", body);
        toast("Roster shift created", "success");
      }
      setEditRosterId(null);
      setRosterForm(emptyRosterForm());
      load();
    } catch (err) {
      toast(errorMessage(err, "Could not save roster shift"), "error");
    }
  };

  const removeRoster = async (id: number) => {
    if (!window.confirm("Delete this roster shift?")) return;
    try {
      await del(`/admin/nurse-schedules/${id}`);
      toast("Roster shift deleted", "success");
      load();
    } catch (err) {
      toast(errorMessage(err, "Could not delete roster shift"), "error");
    }
  };

  const addNurseLeave = async () => {
    if (!leaveForm.nurse_id || !leaveForm.start_date || !leaveForm.end_date) return;
    try {
      await post("/admin/nurse-leaves", {
        nurse_id: Number(leaveForm.nurse_id),
        start_date: leaveForm.start_date,
        end_date: leaveForm.end_date,
        reason: leaveForm.reason || null,
      });
      toast("Nurse leave added", "success");
      setLeaveForm(emptyLeaveForm());
      load();
    } catch (err) {
      toast(errorMessage(err, "Could not add nurse leave"), "error");
    }
  };

  const removeNurseLeave = async (id: number) => {
    if (!window.confirm("Delete this leave record?")) return;
    try {
      await del(`/admin/nurse-leaves/${id}`);
      toast("Nurse leave deleted", "success");
      load();
    } catch (err) {
      toast(errorMessage(err, "Could not delete nurse leave"), "error");
    }
  };

  if (loading) return <Spinner label="Loading scheduling…" />;

  return (
    <div className="page-enter">
      <PageHeader
        title="Nurse scheduling"
        sub="Assign nurses to patients, set shifts, and manage the care roster"
        actions={
          <>
            <button className="btn btn-secondary sm" onClick={load}>
              <RefreshCw size={14} aria-hidden /> Refresh
            </button>
            <button className="btn btn-primary sm" onClick={() => setOpen(true)}>
              <Plus size={14} aria-hidden /> Assign nurse
            </button>
          </>
        }
      />

      <div className="tabs mb-4" role="tablist" aria-label="Nurse scheduling sections">
        <button role="tab" aria-selected={tab === "assignments"} className={tab === "assignments" ? "active" : ""} onClick={() => setTab("assignments")}>
          Assignments
        </button>
        <button role="tab" aria-selected={tab === "roster"} className={tab === "roster" ? "active" : ""} onClick={() => setTab("roster")}>
          Roster &amp; leave
        </button>
        <button role="tab" aria-selected={tab === "history"} className={tab === "history" ? "active" : ""} onClick={() => setTab("history")}>
          History
        </button>
      </div>

      {tab === "assignments" && (
        <>
      <div className="grid cols-4 mb-4 stagger">
        <div className="card stat-card">
          <div className="ico-chip" aria-hidden><User size={22} strokeWidth={2} /></div>
          <div className="body"><span className="label">Nurses</span><span className="value">{nurses.length}</span></div>
        </div>
        <div className="card stat-card">
          <div className="ico-chip" aria-hidden><UserPlus size={22} strokeWidth={2} /></div>
          <div className="body"><span className="label">Patients</span><span className="value">{patients.length}</span></div>
        </div>
        <div className="card stat-card">
          <div className="ico-chip info" aria-hidden><Calendar size={22} strokeWidth={2} /></div>
          <div className="body"><span className="label">Active assignments</span><span className="value">{assignments.filter((a) => a.status === "Active").length}</span></div>
        </div>
        <div className="card stat-card">
          <div className="ico-chip danger" aria-hidden><Trash2 size={22} strokeWidth={2} /></div>
          <div className="body"><span className="label">Cancelled</span><span className="value">{assignments.filter((a) => a.status === "Cancelled").length}</span></div>
        </div>
      </div>

      <div className="grid cols-4 mb-4">
        <Field label="Filter by nurse">
          <select value={filterNurse} onChange={(e) => setFilterNurse(e.target.value)}>
            <option value="">All nurses</option>
            {nurses.map((n) => <option key={n.id} value={n.full_name}>{n.full_name}</option>)}
          </select>
        </Field>
        <Field label="Filter by patient">
          <select value={filterPatient} onChange={(e) => setFilterPatient(e.target.value)}>
            <option value="">All patients</option>
            {patients.map((p) => <option key={p.id} value={p.full_name}>{p.full_name}</option>)}
          </select>
        </Field>
        <Field label="Date">
          <input type="date" value={filterDate} onChange={(e) => setFilterDate(e.target.value)} />
        </Field>
        <Field label="Status">
          <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
            <option value="">All</option>
            <option>Active</option><option>Cancelled</option><option>Completed</option>
          </select>
        </Field>
      </div>

      <div className="card">
        <div className="card-header"><h2 style={{ margin: 0 }}>Assignments</h2></div>
        {filtered.length === 0 ? (
          <EmptyState title="No assignments" body="Create one to see the schedule." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Date</th><th>Shift</th><th>Nurse</th><th>Patient</th>
                  <th>Time</th><th>Care episode</th><th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((a) => (
                  <tr key={a.id}>
                    <td className="nowrap">{a.assignment_date ? new Date(a.assignment_date).toLocaleDateString() : "—"}</td>
                    <td>{a.shift ?? "—"}</td>
                    <td>{a.nurse_name}</td>
                    <td>{a.patient_name} <span className="muted small">({a.patient_ref})</span></td>
                    <td className="nowrap">{a.start_time && a.end_time ? `${a.start_time}–${a.end_time}` : "—"}</td>
                    <td>{a.appointment_ref ?? "—"}</td>
                    <td><StatusBadge status={a.status} /></td>
                    <td className="nowrap">
                      <button className="btn btn-secondary sm" onClick={() => {
                        const row = assignments.find((x) => x.id === a.id);
                        setEditId(a.id);
                        setForm({ patient_id: "", nurse_id: String(row?.nurse_id ?? ""), appointment_id: String(row?.appointment_id ?? ""), assignment_date: row?.assignment_date ?? "", start_time: row?.start_time ?? "", end_time: row?.end_time ?? "", shift: row?.shift ?? "Morning", notes: row?.notes ?? "", status: row?.status ?? "Active" });
                        setEditOpen(true);
                      }}>
                        <Edit2 size={14} aria-hidden /> Edit
                      </button>
                      <button className="btn btn-danger sm" style={{ marginLeft: 6 }} onClick={() => cancelAssignment(a.id)}>
                        <Trash2 size={14} aria-hidden /> Cancel
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
        </>
      )}

      {tab === "roster" && (
        <>
          <div className="grid cols-2 mb-4">
            <div className="card">
              <SectionTitle>Weekly roster</SectionTitle>
              <div className="grid cols-2 mb-4">
                <Field label="Filter by nurse">
                  <select value={filterRosterNurse} onChange={(e) => setFilterRosterNurse(e.target.value)}>
                    <option value="">All nurses</option>
                    {nurses.map((n) => <option key={n.id} value={n.id}>{n.full_name}</option>)}
                  </select>
                </Field>
                <Field label="Filter by shift">
                  <select value={filterRosterShift} onChange={(e) => setFilterRosterShift(e.target.value)}>
                    <option value="">All shifts</option>
                    {ROSTER_SHIFTS.map((shift) => <option key={shift} value={shift}>{shift}</option>)}
                  </select>
                </Field>
              </div>
              {visibleRoster.length === 0 ? (
                <EmptyState title="No matching roster shifts" body="Adjust the filters or add a recurring shift." />
              ) : (
                <div className="table-wrap">
                  <table className="data">
                    <thead>
                      <tr><th>Nurse</th><th>Weekday</th><th>Shift</th><th>Time</th><th>Break</th><th>Ward</th><th>Capacity</th><th>Validity</th><th>Status</th><th /></tr>
                    </thead>
                    <tbody>
                      {visibleRoster.map((r) => (
                        <tr key={r.id}>
                          <td>{nurses.find((n) => n.id === r.nurse_id)?.full_name ?? `Nurse #${r.nurse_id}`}</td>
                          <td>{WEEKDAYS[r.weekday] ?? `Day ${r.weekday}`}</td>
                          <td><StatusBadge status={r.shift} /></td>
                          <td className="nowrap">{r.start_time}–{r.end_time}</td>
                          <td className="nowrap">{r.break_start && r.break_end ? `${r.break_start}–${r.break_end}` : "—"}</td>
                          <td>{r.ward ?? "—"}</td>
                          <td>{r.max_patients} patients</td>
                          <td className="nowrap">{r.valid_from ?? "Any"} – {r.valid_until ?? "open"}</td>
                          <td><StatusBadge status={r.is_active ? "Active" : "Inactive"} /></td>
                          <td className="nowrap">
                            <button className="btn btn-secondary sm" onClick={() => editRoster(r)}><Edit2 size={13} aria-hidden /> Edit</button>
                            <button className="btn btn-danger sm" style={{ marginLeft: 6 }} onClick={() => void removeRoster(r.id)}><Trash2 size={13} aria-hidden /> Delete</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
            <div className="card">
              <SectionTitle>{editRosterId ? "Edit roster shift" : "Add roster shift"}</SectionTitle>
              <Field label="Nurse">
                <select value={rosterForm.nurse_id} onChange={(e) => setRosterForm({ ...rosterForm, nurse_id: e.target.value })}>
                  <option value="">Select nurse…</option>
                  {nurses.map((n) => <option key={n.id} value={n.id}>{n.full_name} ({n.nurse_id})</option>)}
                </select>
              </Field>
              <div className="grid cols-3">
                <Field label="Weekday" hint="0 = Monday">
                  <select value={rosterForm.weekday} onChange={(e) => setRosterForm({ ...rosterForm, weekday: e.target.value })}>
                    {WEEKDAYS.map((name, index) => <option key={name} value={index}>{index} — {name}</option>)}
                  </select>
                </Field>
                <Field label="Shift">
                  <select value={rosterForm.shift} onChange={(e) => setRosterForm({ ...rosterForm, shift: e.target.value })}>
                    {ROSTER_SHIFTS.map((shift) => <option key={shift} value={shift}>{shift}</option>)}
                  </select>
                </Field>
                <Field label="Max patients">
                  <input type="number" min={1} value={rosterForm.max_patients} onChange={(e) => setRosterForm({ ...rosterForm, max_patients: e.target.value })} />
                </Field>
              </div>
              <div className="grid cols-2">
                <Field label="Start time">
                  <input type="time" value={rosterForm.start_time} onChange={(e) => setRosterForm({ ...rosterForm, start_time: e.target.value })} />
                </Field>
                <Field label="End time">
                  <input type="time" value={rosterForm.end_time} onChange={(e) => setRosterForm({ ...rosterForm, end_time: e.target.value })} />
                </Field>
              </div>
              <div className="grid cols-2">
                <Field label="Break start" hint="Optional">
                  <input type="time" value={rosterForm.break_start} onChange={(e) => setRosterForm({ ...rosterForm, break_start: e.target.value })} />
                </Field>
                <Field label="Break end" hint="Optional">
                  <input type="time" value={rosterForm.break_end} onChange={(e) => setRosterForm({ ...rosterForm, break_end: e.target.value })} />
                </Field>
              </div>
              <Field label="Ward" hint="Optional — defaults to the nurse's ward">
                <input value={rosterForm.ward} onChange={(e) => setRosterForm({ ...rosterForm, ward: e.target.value })} />
              </Field>
              <div className="grid cols-2">
                <Field label="Valid from" hint="Optional">
                  <input type="date" value={rosterForm.valid_from} onChange={(e) => setRosterForm({ ...rosterForm, valid_from: e.target.value })} />
                </Field>
                <Field label="Valid until" hint="Optional">
                  <input type="date" value={rosterForm.valid_until} onChange={(e) => setRosterForm({ ...rosterForm, valid_until: e.target.value })} />
                </Field>
              </div>
              <Field label="Active">
                <div className="row" style={{ gap: 8 }}>
                  <input type="checkbox" checked={rosterForm.is_active} onChange={(e) => setRosterForm({ ...rosterForm, is_active: e.target.checked })} />
                  Shift is active
                </div>
              </Field>
              <div className="row mt-4" style={{ gap: 8 }}>
                {editRosterId && (
                  <button className="btn btn-secondary" onClick={() => { setEditRosterId(null); setRosterForm(emptyRosterForm()); }}>
                    Cancel edit
                  </button>
                )}
                <button className="btn btn-primary" disabled={!rosterForm.nurse_id} onClick={() => void saveRoster()}>
                  <Plus size={14} aria-hidden /> {editRosterId ? "Save shift" : "Add shift"}
                </button>
              </div>
            </div>
          </div>

          <div className="grid cols-2">
            <div className="card">
              <SectionTitle>Nurse leave</SectionTitle>
              {nurseLeaves.length === 0 ? (
                <EmptyState title="No leave records" />
              ) : (
                <div className="table-wrap">
                  <table className="data">
                    <thead>
                      <tr><th>Nurse</th><th>From</th><th>To</th><th>Reason</th><th /></tr>
                    </thead>
                    <tbody>
                      {nurseLeaves.map((l) => (
                        <tr key={l.id}>
                          <td>{nurses.find((n) => n.id === l.nurse_id)?.full_name ?? `Nurse #${l.nurse_id}`}</td>
                          <td className="nowrap">{l.start_date}</td>
                          <td className="nowrap">{l.end_date}</td>
                          <td>{l.reason ?? "—"}</td>
                          <td><button className="btn btn-danger sm" onClick={() => void removeNurseLeave(l.id)}><Trash2 size={13} aria-hidden /> Delete</button></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
            <div className="card">
              <SectionTitle>Add leave</SectionTitle>
              <Field label="Nurse">
                <select value={leaveForm.nurse_id} onChange={(e) => setLeaveForm({ ...leaveForm, nurse_id: e.target.value })}>
                  <option value="">Select nurse…</option>
                  {nurses.map((n) => <option key={n.id} value={n.id}>{n.full_name} ({n.nurse_id})</option>)}
                </select>
              </Field>
              <div className="grid cols-2">
                <Field label="Start date">
                  <input type="date" value={leaveForm.start_date} onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })} />
                </Field>
                <Field label="End date">
                  <input type="date" value={leaveForm.end_date} onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })} />
                </Field>
              </div>
              <Field label="Reason" hint="Optional">
                <input value={leaveForm.reason} onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })} />
              </Field>
              <button
                className="btn btn-primary"
                disabled={!leaveForm.nurse_id || !leaveForm.start_date || !leaveForm.end_date}
                onClick={() => void addNurseLeave()}
              >
                <Plus size={14} aria-hidden /> Add leave
              </button>
            </div>
          </div>
        </>
      )}

      {tab === "history" && (
        <div className="card">
          <SectionTitle action={<History size={16} aria-hidden />}>Nurse scheduling history</SectionTitle>
          {history.length === 0 ? (
            <EmptyState title="No history" body="Roster, leave and assignment changes are recorded here." />
          ) : (
            <div className="table-wrap">
              <table className="data">
                <thead><tr><th>When</th><th>Action</th><th>Entity</th><th>By</th><th>Details</th></tr></thead>
                <tbody>
                  {history.map((entry) => (
                    <tr key={entry.id}>
                      <td className="nowrap">{new Date(entry.created_at).toLocaleString()}</td>
                      <td>{entry.action.replace(/_/g, " ")}</td>
                      <td>{entry.entity} #{entry.entity_id}</td>
                      <td>{entry.user_role ?? "—"}</td>
                      <td className="muted">{entry.detail ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {open && (
      <Modal title="Assign nurse to patient" onClose={() => setOpen(false)} wide>
        <Field label="Patient">
          <select value={form.patient_id} onChange={(e) => setForm({ ...form, patient_id: e.target.value })}>
            <option value="">Select patient</option>
            {patients.map((p) => <option key={p.id} value={p.id}>{p.full_name} ({p.patient_id})</option>)}
          </select>
        </Field>
        <Field label="Nurse">
          <select value={form.nurse_id} onChange={(e) => setForm({ ...form, nurse_id: e.target.value })}>
            <option value="">Select nurse</option>
            {nurses.map((n) => <option key={n.id} value={n.id}>{n.full_name} ({n.nurse_id})</option>)}
          </select>
        </Field>
        {form.assignment_date && form.start_time && form.end_time && (
          <>
            {eligible.length > 0 && (
              <p className="muted small mb-4">
                Eligible for this period: {eligible.map((n) => n.full_name).join(", ")}
              </p>
            )}
            {form.nurse_id && !eligible.some((n) => String(n.id) === form.nurse_id) && (
              <div className="banner warn mb-4" role="status">
                The selected nurse is not eligible for this date and time (roster, leave or workload). Choose an eligible nurse before saving.
              </div>
            )}
          </>
        )}
        <Field label="Care episode / appointment (optional)">
          <select value={form.appointment_id} onChange={(e) => setForm({ ...form, appointment_id: e.target.value })}>
            <option value="">None</option>
            {appointments.map((ap) => (
              <option key={ap.id} value={ap.id}>{ap.appointment_id} — {ap.patient_name} with {ap.doctor_name}</option>
            ))}
          </select>
        </Field>
        <div className="grid cols-3">
          <Field label="Date">
            <input type="date" value={form.assignment_date} onChange={(e) => setForm({ ...form, assignment_date: e.target.value })} />
          </Field>
          <Field label="Start time">
            <input type="time" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
          </Field>
          <Field label="End time">
            <input type="time" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
          </Field>
        </div>
        <Field label="Shift">
          <select value={form.shift} onChange={(e) => setForm({ ...form, shift: e.target.value })}>
            {SHIFTS.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </Field>
        <Field label="Care instructions / notes">
          <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} rows={3} placeholder="e.g. Monitor vitals every 4 hours…" />
        </Field>
        <div className="row mt-4" style={{ justifyContent: "flex-end" }}>
          <button className="btn btn-secondary" onClick={() => setOpen(false)}>Cancel</button>
          <button className="btn btn-primary" onClick={save} disabled={!form.patient_id || !form.nurse_id || !form.assignment_date}>
            Save assignment
          </button>
        </div>
      </Modal>
      )}

      {editOpen && (
      <Modal title="Edit assignment" onClose={() => setEditOpen(false)} wide>
        <Field label="Patient (read-only)">
          <input disabled value={assignments.find((a) => a.id === editId)?.patient_name ?? ""} />
        </Field>
        <Field label="Nurse">
          <select value={form.nurse_id} onChange={(e) => setForm({ ...form, nurse_id: e.target.value })}>
            <option value="">Select nurse</option>
            {nurses.map((n) => <option key={n.id} value={n.id}>{n.full_name} ({n.nurse_id})</option>)}
          </select>
        </Field>
        <Field label="Care episode / appointment (optional)">
          <select value={form.appointment_id} onChange={(e) => setForm({ ...form, appointment_id: e.target.value })}>
            <option value="">None</option>
            {appointments.map((ap) => (
              <option key={ap.id} value={ap.id}>{ap.appointment_id} — {ap.patient_name}</option>
            ))}
          </select>
        </Field>
        <div className="grid cols-3">
          <Field label="Date">
            <input type="date" value={form.assignment_date} onChange={(e) => setForm({ ...form, assignment_date: e.target.value })} />
          </Field>
          <Field label="Start time">
            <input type="time" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
          </Field>
          <Field label="End time">
            <input type="time" value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
          </Field>
        </div>
        <Field label="Shift">
          <select value={form.shift} onChange={(e) => setForm({ ...form, shift: e.target.value })}>
            {SHIFTS.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </Field>
        <Field label="Status">
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <option>Active</option><option>Cancelled</option><option>Completed</option>
          </select>
        </Field>
        <Field label="Care instructions / notes">
          <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} rows={3} />
        </Field>
        <div className="row mt-4" style={{ justifyContent: "flex-end" }}>
          <button className="btn btn-secondary" onClick={() => setEditOpen(false)}>Cancel</button>
          <button className="btn btn-primary" onClick={update}>Save changes</button>
        </div>
      </Modal>
      )}
    </div>
  );
}