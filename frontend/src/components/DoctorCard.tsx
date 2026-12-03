/** Real doctor profile card with a safe photo URL and initials fallback. */
import { useState } from "react";
import { CalendarDays, Stethoscope } from "lucide-react";
import { Avatar } from "./ui";

export interface DoctorCardDoctor {
  id: number;
  doctor_id?: string | null;
  name?: string | null;
  specialization?: string | null;
  department?: string | null;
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

/** Only http(s) URLs are rendered. Broken images fall back to initials. */
function safePhotoUrl(value?: string | null): string | null {
  if (!value) return null;
  try {
    const url = new URL(value, window.location.origin);
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}

function pythonWeekday(isoDate: string): number | null {
  const date = new Date(`${isoDate}T12:00:00`);
  return Number.isNaN(date.getTime()) ? null : (date.getDay() + 6) % 7;
}

export function DoctorCard({
  doctor,
  date,
  compact = false,
  hint,
}: {
  doctor: DoctorCardDoctor;
  date?: string;
  compact?: boolean;
  hint?: string;
}) {
  const [imageFailed, setImageFailed] = useState(false);
  const photo = imageFailed ? null : safePhotoUrl(doctor.photo_url);
  const weekday = date ? pythonWeekday(date) : null;
  const scheduled =
    weekday === null
      ? null
      : (doctor.schedules ?? []).some(
          (s) =>
            s.weekday === weekday &&
            (!s.valid_from || date! >= s.valid_from) &&
            (!s.valid_until || date! <= s.valid_until),
        );
  const slots = (doctor.schedules ?? [])
    .filter((s) => scheduled === null || s.weekday === weekday)
    .slice(0, 2)
    .map((s) => `${s.shift ? `${s.shift} · ` : ""}${s.start_time ?? "—"}–${s.end_time ?? "—"}`);

  return (
    <div className={`doctor-card${compact ? " compact" : ""}`}>
      <div className="doctor-photo" aria-hidden>
        {photo ? (
          <img src={photo} alt="" onError={() => setImageFailed(true)} />
        ) : (
          <Avatar name={doctor.name ?? "Doctor"} size={compact ? "sm" : "lg"} />
        )}
      </div>
      <div className="doctor-info">
        <div className="doctor-name">{doctor.name ?? "Doctor"}</div>
        <div className="small muted">
          {doctor.doctor_id ? `${doctor.doctor_id} · ` : ""}
          {doctor.specialization || doctor.department || "General practice"}
        </div>
        {doctor.experience_years != null && (
          <div className="small muted">{doctor.experience_years} years of experience</div>
        )}
        {date && scheduled !== null && (
          <div className="doctor-availability">
            <CalendarDays size={14} aria-hidden />
            {scheduled ? `Scheduled on ${date}` : "No schedule on this date"}
          </div>
        )}
        {slots.length > 0 && (
          <div className="small muted">
            <Stethoscope size={13} aria-hidden /> {slots.join(" · ")}
          </div>
        )}
        {hint && <div className="small muted">{hint}</div>}
      </div>
    </div>
  );
}
