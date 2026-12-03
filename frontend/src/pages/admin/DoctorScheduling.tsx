/** Admin doctor scheduling: shifts, recurring schedules, leave, calendar and shift settings. */
import { useEffect, useState } from "react";
import {
  CalendarDays,
  CheckCircle2,
  History,
  Pencil,
  Plus,
  RefreshCw,
  Stethoscope,
  Trash2,
  Users,
} from "lucide-react";
import { api, del, get, post, put, RequestError } from "../../lib/api";
import {
  EmptyState,
  Field,
  Modal,
  PageHeader,
  SectionTitle,
  Spinner,
  StatCard,
  StatusBadge,
  useToast,
} from "../../components/ui";

type Shift = "MORNING" | "EVENING" | "NIGHT";
type Tab = "schedules" | "leaves" | "calendar" | "shifts" | "history";

const SHIFTS: Shift[] = ["MORNING", "EVENING", "NIGHT"];
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

interface Doctor {
  id: number;
  doctor_id?: string;
  full_name?: string;
  name?: string;
  specialization?: string | null;
  department?: string | null;
  is_available?: boolean;
}

interface DoctorSchedule {
  id: number;
  doctor_id: number;
  weekday: number;
  shift: string;
  start_time: string;
  end_time: string;
  break_start?: string | null;
  break_end?: string | null;
  slot_minutes: number;
  max_per_slot: number;
  is_active: boolean;
  valid_from?: string | null;
  valid_until?: string | null;
}

interface DoctorLeave {
  id: number;
  doctor_id: number;
  start_date: string;
  end_date: string;
  reason?: string | null;
}

interface ShiftBounds {
  start_time: string;
  end_time: string;
}
type ShiftSettings = Record<Shift, ShiftBounds>;

interface CalendarEvent {
  date: string;
  end_date?: string;
  type: string;
  staff_id?: number;
  staff_name?: string;
  shift?: string | null;
  start_time?: string;
  end_time?: string;
  ward?: string | null;
  reason?: string | null;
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

interface ScheduleForm {
  doctor_id: string;
  weekday: string;
  shift: Shift;
  start_time: string;
  end_time: string;
  slot_minutes: string;
  max_per_slot: string;
  break_start: string;
  break_end: string;
  valid_from: string;
  valid_until: string;
  is_active: boolean;
}

const localDay = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

const addDays = (days: number) => {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return localDay(date);
};

const emptyScheduleForm = (): ScheduleForm => ({
  doctor_id: "",
  weekday: "0",
  shift: "MORNING",
  start_time: "06:00",
  end_time: "14:00",
  slot_minutes: "20",
  max_per_slot: "1",
  break_start: "",
  break_end: "",
  valid_from: "",
  valid_until: "",
  is_active: true,
});

const emptyLeaveForm = () => ({ doctor_id: "", start_date: "", end_date: "", reason: "" });

const errorMessage = (error: unknown, fallback: string) =>
  error instanceof RequestError ? error.message : error instanceof Error ? error.message : fallback;

export function DoctorScheduling() {
  const [tab, setTab] = useState<Tab>("schedules");
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [schedules, setSchedules] = useState<DoctorSchedule[]>([]);
  const [leaves, setLeaves] = useState<DoctorLeave[]>([]);
  const [settings, setSettings] = useState<ShiftSettings | null>(null);
  const [draftSettings, setDraftSettings] = useState<ShiftSettings | null>(null);
  const [calendar, setCalendar] = useState<CalendarEvent[]>([]);
  const [history, setHistory] = useState<AuditEntry[]>([]);
  const [filterDoctor, setFilterDoctor] = useState("");
  const [filterShift, setFilterShift] = useState("");
  const [range, setRange] = useState({ start: localDay(new Date()), end: addDays(30) });
  const [scheduleOpen, setScheduleOpen] = useState(false);
  const [editingSchedule, setEditingSchedule] = useState<number | null>(null);
  const [scheduleForm, setScheduleForm] = useState<ScheduleForm>(emptyScheduleForm);
  const [leaveForm, setLeaveForm] = useState(emptyLeaveForm);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const doctorName = (id: number) => {
    const doctor = doctors.find((d) => d.id === id);
    return doctor ? doctor.full_name ?? doctor.name ?? doctor.doctor_id ?? `Doctor #${id}` : `Doctor #${id}`;
  };

  const loadDoctors = async () => {
    try {
      setDoctors(await get<Doctor[]>("/admin/doctors"));
    } catch (error) {
      toast(errorMessage(error, "Could not load doctors"), "error");
    }
  };

  const loadSchedules = async () => {
    try {
      setSchedules(await get<DoctorSchedule[]>("/admin/doctor-schedules"));
    } catch (error) {
      toast(errorMessage(error, "Could not load schedules"), "error");
    }
  };

  const loadLeaves = async () => {
    try {
      setLeaves(await get<DoctorLeave[]>("/admin/doctor-leaves"));
    } catch (error) {
      toast(errorMessage(error, "Could not load leave records"), "error");
    }
  };

  const loadSettings = async () => {
    try {
      const data = await get<ShiftSettings>("/admin/shift-settings");
      setSettings(data);
      setDraftSettings(data);
    } catch (error) {
      toast(errorMessage(error, "Could not load shift settings"), "error");
    }
  };

  useEffect(() => {
    void Promise.allSettled([loadDoctors(), loadSchedules(), loadLeaves(), loadSettings()]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (tab !== "calendar" || !range.start || !range.end) return;
    let active = true;
    get<CalendarEvent[]>(
      `/admin/calendar?start=${encodeURIComponent(range.start)}&end=${encodeURIComponent(range.end)}`,
    )
      .then((data) => active && setCalendar(data ?? []))
      .catch((error) => {
        if (!active) return;
        setCalendar([]);
        toast(errorMessage(error, "Could not load calendar"), "error");
      });
    return () => {
      active = false;
    };
  }, [tab, range.start, range.end, toast]);

  useEffect(() => {
    if (tab !== "history") return;
    let active = true;
    get<{ logs: AuditEntry[] }>(
      "/admin/audit-logs?entity=doctor_schedule,doctor_leave,settings",
    )
      .then((data) => active && setHistory(data.logs ?? []))
      .catch((error) => {
        if (active) toast(errorMessage(error, "Could not load audit history"), "error");
      });
    return () => { active = false; };
  }, [tab, toast]);

  const weekdayLabel = (value: number) => WEEKDAYS[value] ?? `Day ${value}`;

  const editSchedule = (row: DoctorSchedule) => {
    setEditingSchedule(row.id);
    setScheduleForm({
      doctor_id: String(row.doctor_id),
      weekday: String(row.weekday),
      shift: SHIFTS.includes(row.shift as Shift) ? (row.shift as Shift) : "MORNING",
      start_time: row.start_time,
      end_time: row.end_time,
      slot_minutes: String(row.slot_minutes),
      max_per_slot: String(row.max_per_slot),
      break_start: row.break_start ?? "",
      break_end: row.break_end ?? "",
      valid_from: row.valid_from ?? "",
      valid_until: row.valid_until ?? "",
      is_active: row.is_active,
    });
    setScheduleOpen(true);
  };

  const saveSchedule = async () => {
    if (!scheduleForm.doctor_id) return;
    const body = {
      doctor_id: Number(scheduleForm.doctor_id),
      weekday: Number(scheduleForm.weekday),
      shift: scheduleForm.shift,
      start_time: scheduleForm.start_time,
      end_time: scheduleForm.end_time,
      slot_minutes: Number(scheduleForm.slot_minutes),
      max_per_slot: Number(scheduleForm.max_per_slot),
      break_start: scheduleForm.break_start || null,
      break_end: scheduleForm.break_end || null,
      valid_from: scheduleForm.valid_from || null,
      valid_until: scheduleForm.valid_until || null,
      is_active: scheduleForm.is_active,
    };
    setBusy(true);
    try {
      if (editingSchedule) {
        await put(`/admin/doctor-schedules/${editingSchedule}`, body);
        toast("Schedule updated", "success");
      } else {
        await post("/admin/doctor-schedules", body);
        toast("Schedule created", "success");
      }
      setScheduleOpen(false);
      setEditingSchedule(null);
      setScheduleForm(emptyScheduleForm());
      await loadSchedules();
    } catch (error) {
      toast(errorMessage(error, "Could not save schedule"), "error");
    } finally {
      setBusy(false);
    }
  };

  const removeSchedule = async (row: DoctorSchedule) => {
    if (!window.confirm(`Delete the ${weekdayLabel(row.weekday)} schedule for ${doctorName(row.doctor_id)}?`)) return;
    try {
      await del(`/admin/doctor-schedules/${row.id}`);
      toast("Schedule deleted", "success");
      await loadSchedules();
    } catch (error) {
      toast(errorMessage(error, "Could not delete schedule"), "error");
    }
  };

  const addLeave = async () => {
    if (!leaveForm.doctor_id || !leaveForm.start_date || !leaveForm.end_date) return;
    try {
      await post("/admin/doctor-leaves", {
        doctor_id: Number(leaveForm.doctor_id),
        start_date: leaveForm.start_date,
        end_date: leaveForm.end_date,
        reason: leaveForm.reason || null,
      });
      toast("Leave added", "success");
      setLeaveForm(emptyLeaveForm());
      await loadLeaves();
    } catch (error) {
      toast(errorMessage(error, "Could not add leave"), "error");
    }
  };

  const removeLeave = async (row: DoctorLeave) => {
    if (!window.confirm(`Delete this leave for ${doctorName(row.doctor_id)}?`)) return;
    try {
      await del(`/admin/doctor-leaves/${row.id}`);
      toast("Leave deleted", "success");
      await loadLeaves();
    } catch (error) {
      toast(errorMessage(error, "Could not delete leave"), "error");
    }
  };

  const toggleAvailability = async (doctor: Doctor, is_available: boolean) => {
    try {
      await api(`/admin/doctors/${doctor.id}/availability`, {
        method: "PATCH",
        body: JSON.stringify({ is_available }),
      });
      toast("Availability updated", "success");
    } catch (error) {
      toast(errorMessage(error, "Could not update availability"), "error");
    } finally {
      await loadDoctors();
    }
  };

  const saveShiftSettings = async () => {
    if (!draftSettings) return;
    setBusy(true);
    try {
      await put("/admin/shift-settings", draftSettings);
      toast("Shift settings saved", "success");
      await loadSettings();
    } catch (error) {
      toast(errorMessage(error, "Could not save shift settings"), "error");
    } finally {
      setBusy(false);
    }
  };

  const activeSchedules = schedules.filter((s) => s.is_active).length;
  const visibleSchedules = schedules.filter((s) =>
    (!filterDoctor || String(s.doctor_id) === filterDoctor) &&
    (!filterShift || s.shift === filterShift),
  );

  return (
    <div className="page-enter">
      <PageHeader
        title="Doctor scheduling"
        sub="Configure working shifts, availability, leave and the staff calendar"
        actions={
          <button className="btn btn-secondary sm" onClick={() => void Promise.allSettled([loadDoctors(), loadSchedules(), loadLeaves(), loadSettings()])}>
            <RefreshCw size={14} aria-hidden /> Refresh
          </button>
        }
      />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Doctors" value={doctors.length} icon={Users} />
        <StatCard label="Schedules" value={schedules.length} icon={CalendarDays} tone="info" />
        <StatCard label="Active schedules" value={activeSchedules} icon={CheckCircle2} tone="ok" />
        <StatCard label="Leave records" value={leaves.length} icon={Stethoscope} tone="warn" />
      </div>

      <div className="tabs mb-4" role="tablist" aria-label="Doctor scheduling sections">
        {([
          ["schedules", "Doctor schedules"],
          ["leaves", "Leave & availability"],
          ["calendar", "Calendar"],
          ["shifts", "Shift settings"],
          ["history", "History"],
        ] as [Tab, string][]).map(([key, label]) => (
          <button
            key={key}
            role="tab"
            aria-selected={tab === key}
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "schedules" && (
        <div className="card">
          <SectionTitle
            action={
              <button
                className="btn btn-primary sm"
                onClick={() => {
                  setEditingSchedule(null);
                  setScheduleForm(emptyScheduleForm());
                  setScheduleOpen(true);
                }}
                disabled={doctors.length === 0}
              >
                <Plus size={14} aria-hidden /> Add schedule
              </button>
            }
          >
            Recurring schedules
          </SectionTitle>
          <div className="grid cols-2 mb-4">
            <Field label="Filter by doctor">
              <select value={filterDoctor} onChange={(e) => setFilterDoctor(e.target.value)}>
                <option value="">All doctors</option>
                {doctors.map((d) => <option key={d.id} value={d.id}>{d.full_name ?? d.name ?? d.doctor_id}</option>)}
              </select>
            </Field>
            <Field label="Filter by shift">
              <select value={filterShift} onChange={(e) => setFilterShift(e.target.value)}>
                <option value="">All shifts</option>
                {SHIFTS.map((shift) => <option key={shift} value={shift}>{shift}</option>)}
              </select>
            </Field>
          </div>
          {doctors.length === 0 ? (
            <EmptyState title="No doctors available" body="Add doctors before configuring schedules." />
          ) : visibleSchedules.length === 0 ? (
            <EmptyState title="No matching schedules" body="Adjust the filters or add a weekly schedule." />
          ) : (
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th>Doctor</th><th>Weekday</th><th>Shift</th><th>Start–end</th>
                    <th>Duration</th><th>Capacity</th><th>Break</th><th>Validity</th>
                    <th>Status</th><th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleSchedules.map((row) => (
                    <tr key={row.id}>
                      <td>{doctorName(row.doctor_id)}</td>
                      <td>{weekdayLabel(row.weekday)}</td>
                      <td><StatusBadge status={row.shift} /></td>
                      <td className="nowrap">{row.start_time}–{row.end_time}</td>
                      <td>{row.slot_minutes} min</td>
                      <td>{row.max_per_slot}/slot</td>
                      <td className="nowrap">{row.break_start && row.break_end ? `${row.break_start}–${row.break_end}` : "—"}</td>
                      <td className="nowrap">{row.valid_from ?? "Any"} – {row.valid_until ?? "open"}</td>
                      <td><StatusBadge status={row.is_active ? "Active" : "Inactive"} /></td>
                      <td className="nowrap">
                        <button className="btn btn-secondary sm" onClick={() => editSchedule(row)}>
                          <Pencil size={13} aria-hidden /> Edit
                        </button>
                        <button className="btn btn-danger sm" style={{ marginLeft: 6 }} onClick={() => void removeSchedule(row)}>
                          <Trash2 size={13} aria-hidden /> Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "leaves" && (
        <>
          <div className="grid cols-2 mb-4">
            <div className="card">
              <SectionTitle>Leave records</SectionTitle>
              {leaves.length === 0 ? (
                <EmptyState title="No leave records" body="Add leave to block bookings on specific dates." />
              ) : (
                <div className="table-wrap">
                  <table className="data">
                    <thead>
                      <tr><th>Doctor</th><th>From</th><th>To</th><th>Reason</th><th /></tr>
                    </thead>
                    <tbody>
                      {leaves.map((row) => (
                        <tr key={row.id}>
                          <td>{doctorName(row.doctor_id)}</td>
                          <td className="nowrap">{row.start_date}</td>
                          <td className="nowrap">{row.end_date}</td>
                          <td>{row.reason ?? "—"}</td>
                          <td>
                            <button className="btn btn-danger sm" onClick={() => void removeLeave(row)}>
                              <Trash2 size={13} aria-hidden /> Delete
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
              <SectionTitle>Add leave</SectionTitle>
              <Field label="Doctor">
                <select value={leaveForm.doctor_id} onChange={(e) => setLeaveForm({ ...leaveForm, doctor_id: e.target.value })}>
                  <option value="">Select doctor…</option>
                  {doctors.map((d) => (
                    <option key={d.id} value={d.id}>{d.full_name ?? d.name ?? d.doctor_id}</option>
                  ))}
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
                disabled={!leaveForm.doctor_id || !leaveForm.start_date || !leaveForm.end_date}
                onClick={() => void addLeave()}
              >
                <Plus size={14} aria-hidden /> Add leave
              </button>
            </div>
          </div>
          <div className="card">
            <SectionTitle>Availability</SectionTitle>
            {doctors.length === 0 ? (
              <EmptyState title="No doctors found" />
            ) : (
              <div className="grid cols-3">
                {doctors.map((doctor) => (
                  <label key={doctor.id} className="row" style={{ gap: 8 }}>
                    <input
                      type="checkbox"
                      checked={doctor.is_available ?? false}
                      onChange={(e) => void toggleAvailability(doctor, e.target.checked)}
                    />
                    <span>{doctor.full_name ?? doctor.name ?? doctor.doctor_id}</span>
                    <StatusBadge status={(doctor.is_available ?? false) ? "Available" : "Unavailable"} />
                  </label>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      {tab === "calendar" && (
        <div className="card">
          <SectionTitle
            action={
              <div className="row">
                <Field label="Start">
                  <input type="date" value={range.start} onChange={(e) => setRange({ ...range, start: e.target.value })} />
                </Field>
                <Field label="End">
                  <input type="date" value={range.end} onChange={(e) => setRange({ ...range, end: e.target.value })} />
                </Field>
              </div>
            }
          >
            Staff calendar
          </SectionTitle>
          {calendar.length === 0 ? (
            <EmptyState title="No calendar events" body="Adjust the date range to see scheduled shifts and leave." />
          ) : (
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr><th>Date</th><th>Type</th><th>Staff</th><th>Shift</th><th>Time</th><th>Details</th></tr>
                </thead>
                <tbody>
                  {calendar.map((event, index) => (
                    <tr key={`${event.date}-${event.type}-${event.staff_id ?? index}`}>
                      <td className="nowrap">
                        {event.date}
                        {event.end_date && <div className="muted small">to {event.end_date}</div>}
                      </td>
                      <td><StatusBadge status={event.type.replace(/_/g, " ")} /></td>
                      <td>{event.staff_name ?? `Staff #${event.staff_id ?? "—"}`}</td>
                      <td>{event.shift ?? "—"}</td>
                      <td className="nowrap">{event.start_time && event.end_time ? `${event.start_time}–${event.end_time}` : "—"}</td>
                      <td>{event.ward ?? event.reason ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "shifts" && (
        <div className="card">
          <SectionTitle
            action={
              <button className="btn btn-primary sm" onClick={() => void saveShiftSettings()} disabled={!draftSettings || busy}>
                Save shift settings
              </button>
            }
          >
            Shift settings
          </SectionTitle>
          {!draftSettings ? (
            <Spinner label="Loading shift settings…" />
          ) : (
            <div className="grid cols-3">
              {SHIFTS.map((shift) => (
                <div key={shift}>
                  <SectionTitle>{shift}</SectionTitle>
                  <Field label="Start time">
                    <input
                      type="time"
                      value={draftSettings[shift].start_time}
                      onChange={(e) =>
                        setDraftSettings((prev) =>
                          prev ? { ...prev, [shift]: { ...prev[shift], start_time: e.target.value } } : prev,
                        )
                      }
                    />
                  </Field>
                  <Field label="End time">
                    <input
                      type="time"
                      value={draftSettings[shift].end_time}
                      onChange={(e) =>
                        setDraftSettings((prev) =>
                          prev ? { ...prev, [shift]: { ...prev[shift], end_time: e.target.value } } : prev,
                        )
                      }
                    />
                  </Field>
                  <p className="muted small">Current: {settings?.[shift].start_time} – {settings?.[shift].end_time}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "history" && (
        <div className="card">
          <SectionTitle action={<History size={16} aria-hidden />}>Schedule audit history</SectionTitle>
          {history.length === 0 ? (
            <EmptyState title="No history" body="Schedule changes will be recorded here." />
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

      {scheduleOpen && (
        <Modal
          title={editingSchedule ? "Edit doctor schedule" : "Add doctor schedule"}
          onClose={() => setScheduleOpen(false)}
          wide
        >
          <Field label="Doctor">
            <select
              value={scheduleForm.doctor_id}
              onChange={(e) => setScheduleForm({ ...scheduleForm, doctor_id: e.target.value })}
            >
              <option value="">Select doctor…</option>
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>{d.full_name ?? d.name ?? d.doctor_id}</option>
              ))}
            </select>
          </Field>
          <div className="grid cols-3">
            <Field label="Weekday" hint="0 = Monday, 6 = Sunday">
              <select
                value={scheduleForm.weekday}
                onChange={(e) => setScheduleForm({ ...scheduleForm, weekday: e.target.value })}
              >
                {WEEKDAYS.map((name, index) => (
                  <option key={name} value={index}>{index} — {name}</option>
                ))}
              </select>
            </Field>
            <Field label="Shift">
              <select
                value={scheduleForm.shift}
                onChange={(e) => setScheduleForm({ ...scheduleForm, shift: e.target.value as Shift })}
              >
                {SHIFTS.map((shift) => <option key={shift} value={shift}>{shift}</option>)}
              </select>
            </Field>
            <Field label="Active">
              <div className="row" style={{ gap: 8 }}>
                <input
                  type="checkbox"
                  checked={scheduleForm.is_active}
                  onChange={(e) => setScheduleForm({ ...scheduleForm, is_active: e.target.checked })}
                />
                Schedule is active
              </div>
            </Field>
          </div>
          <div className="grid cols-2">
            <Field label="Start time">
              <input type="time" value={scheduleForm.start_time} onChange={(e) => setScheduleForm({ ...scheduleForm, start_time: e.target.value })} />
            </Field>
            <Field label="End time">
              <input type="time" value={scheduleForm.end_time} onChange={(e) => setScheduleForm({ ...scheduleForm, end_time: e.target.value })} />
            </Field>
          </div>
          <div className="grid cols-2">
            <Field label="Slot duration (minutes)">
              <input type="number" min={5} max={240} value={scheduleForm.slot_minutes} onChange={(e) => setScheduleForm({ ...scheduleForm, slot_minutes: e.target.value })} />
            </Field>
            <Field label="Max per slot">
              <input type="number" min={1} value={scheduleForm.max_per_slot} onChange={(e) => setScheduleForm({ ...scheduleForm, max_per_slot: e.target.value })} />
            </Field>
          </div>
          <div className="grid cols-2">
            <Field label="Break start" hint="Optional">
              <input type="time" value={scheduleForm.break_start} onChange={(e) => setScheduleForm({ ...scheduleForm, break_start: e.target.value })} />
            </Field>
            <Field label="Break end" hint="Optional">
              <input type="time" value={scheduleForm.break_end} onChange={(e) => setScheduleForm({ ...scheduleForm, break_end: e.target.value })} />
            </Field>
          </div>
          <div className="grid cols-2">
            <Field label="Valid from" hint="Optional">
              <input type="date" value={scheduleForm.valid_from} onChange={(e) => setScheduleForm({ ...scheduleForm, valid_from: e.target.value })} />
            </Field>
            <Field label="Valid until" hint="Optional">
              <input type="date" value={scheduleForm.valid_until} onChange={(e) => setScheduleForm({ ...scheduleForm, valid_until: e.target.value })} />
            </Field>
          </div>
          <div className="row mt-4" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-secondary" onClick={() => setScheduleOpen(false)}>Cancel</button>
            <button
              className="btn btn-primary"
              disabled={busy || !scheduleForm.doctor_id || !scheduleForm.start_time || !scheduleForm.end_time}
              onClick={() => void saveSchedule()}
            >
              {busy ? "Saving…" : editingSchedule ? "Save changes" : "Create schedule"}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
