import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, Info, Stethoscope } from "lucide-react";
import { get, post, RequestError } from "../../lib/api";
import { EmptyState, Field, PageHeader, useToast } from "../../components/ui";
import { DoctorCard } from "../../components/DoctorCard";

interface Doctor {
  id: number;
  doctor_id?: string | null;
  name: string;
  specialization?: string | null;
  department?: string | null;
  department_id: number | null;
  experience_years?: number | null;
  is_available?: boolean | null;
  photo_url?: string | null;
  schedules?: {
    weekday: number;
    shift?: string | null;
    start_time?: string | null;
    end_time?: string | null;
    valid_from?: string | null;
    valid_until?: string | null;
  }[];
}

interface Department {
  id: number;
  name: string;
  doctor_count: number;
}

interface Slot {
  slot_start: string;
  slot_end?: string | null;
  available: boolean;
  booked: number;
  capacity: number;
  shift?: string | null;
}

interface SlotsResponse {
  slots: Slot[];
  message: string | null;
}

/** Local calendar date (toISOString() shifts to UTC and can show the wrong day). */
const localDay = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

const tomorrowLocal = () => {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  return localDay(date);
};

const timeLabel = (value?: string | null) =>
  value ? new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "—";

const errorMessage = (error: unknown, fallback: string) =>
  error instanceof RequestError ? error.message : error instanceof Error ? error.message : fallback;

export function BookAppointment() {
  const [departments, setDepartments] = useState<Department[]>([]);
  const [departmentId, setDepartmentId] = useState<number | null>(null);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [selectedDoctor, setSelectedDoctor] = useState<number | null>(null);
  const [booked, setBooked] = useState<string | null>(null);
  const [day, setDay] = useState(tomorrowLocal);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [slotMessage, setSlotMessage] = useState<string | null>(null);
  const [selectedSlot, setSelectedSlot] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  useEffect(() => {
    get<Department[]>("/doctors/departments")
      .then(setDepartments)
      .catch(() => setDepartments([]));
  }, []);

  // Only active doctors with a schedule valid on the chosen day should be offered.
  useEffect(() => {
    let active = true;
    setDoctors([]);
    setSelectedDoctor(null);
    setSelectedSlot(null);
    setSlots([]);
    setSlotMessage(null);
    const query = new URLSearchParams({ day });
    if (departmentId) query.set("department_id", String(departmentId));
    get<Doctor[]>(`/doctors?${query.toString()}`)
      .then((data) => active && setDoctors(data))
      .catch((error) => {
        if (!active) return;
        setDoctors([]);
        toast(errorMessage(error, "Could not load doctors"), "error");
      });
    return () => {
      active = false;
    };
  }, [day, departmentId, toast]);

  useEffect(() => {
    if (!selectedDoctor || !day) return;
    let active = true;
    setSelectedSlot(null);
    setSlots([]);
    setSlotMessage(null);
    get<SlotsResponse>(
      `/appointments/doctors/${selectedDoctor}/slots?day=${encodeURIComponent(day)}`,
    )
      .then(({ slots: data, message }) => {
        if (!active) return;
        setSlots(data ?? []);
        setSlotMessage(message ?? null);
      })
      .catch((error) => {
        if (!active) return;
        setSlots([]);
        setSlotMessage(errorMessage(error, "Could not load slots."));
        toast(errorMessage(error, "Could not load slots"), "error");
      });
    return () => {
      active = false;
    };
  }, [selectedDoctor, day, toast]);

  const book = async () => {
    if (!selectedDoctor || !selectedSlot) return;
    setBusy(true);
    setBooked(null);
    try {
      const doc = doctors.find((d) => d.id === selectedDoctor);
      const result = await post<{ appointment_id: string; status: string }>("/appointments", {
        doctor_id: selectedDoctor,
        department_id: doc?.department_id ?? null,
        slot_start: selectedSlot,
        reason: reason || null,
        is_follow_up: false,
      });
      toast("Appointment request sent", "success");
      setBooked(
        `Request ${result.appointment_id} is ${result.status.toLowerCase()} and awaiting hospital confirmation. A nurse will be assigned after confirmation.`,
      );
      setSelectedSlot(null);
    } catch (error) {
      toast(errorMessage(error, "Booking failed"), "error");
    } finally {
      setBusy(false);
    }
  };

  const step = selectedSlot ? 3 : selectedDoctor ? 2 : 1;
  const selectedDoctorDetails = doctors.find((d) => d.id === selectedDoctor);

  return (
    <div className="page-enter">
      <PageHeader title="Book an appointment" sub="Choose a doctor, pick a free slot and confirm" />

      {booked && (
        <div className="banner ok mb-4" role="status">
          <Info size={16} className="b-ico" aria-hidden />
          <span>
            {booked} <Link to="/patient/appointments">View my appointments</Link>
          </span>
        </div>
      )}

      <div className="stepper" aria-hidden>
        <span className={`step ${step === 1 ? "active" : step > 1 ? "done" : ""}`}>
          <span className="num">1</span> <Stethoscope size={14} /> Doctor
        </span>
        <span className={`step ${step === 2 ? "active" : step > 2 ? "done" : ""}`}>
          <span className="num">2</span> <CalendarDays size={14} /> Date &amp; time
        </span>
        <span className={`step ${step === 3 ? "active" : ""}`}>
          <span className="num">3</span> Confirm
        </span>
      </div>

      <div className="card" style={{ maxWidth: 760 }}>
        <Field label="Department" hint="Optional filter — only active departments are shown">
          <select
            value={departmentId ?? ""}
            onChange={(e) => setDepartmentId(Number(e.target.value) || null)}
          >
            <option value="">All departments</option>
            {departments.map((dept) => (
              <option key={dept.id} value={dept.id}>{dept.name} ({dept.doctor_count})</option>
            ))}
          </select>
        </Field>
        <Field label="Doctor" hint={doctors.length === 0 ? "No doctors are scheduled on this date" : undefined}>
          <select
            value={selectedDoctor ?? ""}
            onChange={(e) => setSelectedDoctor(Number(e.target.value) || null)}
          >
            <option value="">Choose a doctor…</option>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} — {d.department ?? "General"}
                {d.specialization ? ` (${d.specialization})` : ""}
              </option>
            ))}
          </select>
        </Field>

        {selectedDoctorDetails && (
          <div className="mb-4">
            <DoctorCard
              doctor={selectedDoctorDetails}
              date={day}
              hint="Profile and schedule are loaded from the hospital directory; the photo is shown only when one is on file."
            />
          </div>
        )}

        <Field label="Preferred date">
          <input
            type="date"
            value={day}
            min={localDay(new Date())}
            onChange={(e) => setDay(e.target.value)}
          />
        </Field>

        {selectedDoctor && (
          <>
            <label style={{ fontWeight: 550, fontSize: 13 }}>Available slots</label>
            {slotMessage && (
              <div className="banner info mt-4" role="status">
                <Info size={16} className="b-ico" aria-hidden />
                <span>{slotMessage}</span>
              </div>
            )}
            {slots.length === 0 ? (
              <EmptyState
                title={slotMessage ?? "No slots available"}
                body="Choose another date or doctor to see bookable slots."
              />
            ) : (
              <div className="slots mb-4 mt-4">
                {slots.map((s) => (
                  <button
                    key={s.slot_start}
                    className={`slot ${selectedSlot === s.slot_start ? "selected" : ""}`}
                    disabled={!s.available}
                    title={`${s.shift ?? "Shift"} · ${s.booked}/${s.capacity} booked`}
                    onClick={() => setSelectedSlot(s.slot_start)}
                  >
                    <span>{timeLabel(s.slot_start)}–{timeLabel(s.slot_end)}</span>
                    <span className="muted small" style={{ display: "block" }}>
                      {s.shift ?? "Shift"} · {s.booked}/{s.capacity} booked
                    </span>
                  </button>
                ))}
              </div>
            )}
          </>
        )}

        <Field label="Reason for visit" hint="Optional">
          <textarea rows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
        </Field>

        <button className="btn btn-primary" disabled={!selectedSlot || busy} onClick={book}>
          {busy ? "Booking…" : "Confirm booking"}
        </button>
      </div>
    </div>
  );
}
