import { useEffect, useState } from "react";
import { get, post, put, del } from "../lib/api";
import { EmptyState, Field, Modal, Spinner, useToast } from "./ui";

interface Nurse { id: number; nurse_id: string; full_name: string; username: string; ward?: string; is_active: boolean }
interface Assignment {
  id: number; patient_id: number; nurse_id?: number; nurse_name?: string; doctor_id?: number;
  appointment_id?: number; assignment_date?: string; start_time?: string; end_time?: string;
  shift?: string; status: string; notes?: string; assigned_at: string;
}

const SHIFTS = ["Morning", "Afternoon", "Evening", "Night"] as const;

const localDay = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

interface EligibleNurse { id: number; full_name: string; shift?: string }

export function AssignNurseModal({
  patientId, patientName, appointmentId, existingAssignment, onClose, onSaved,
}: {
  patientId: number;
  patientName: string;
  appointmentId?: string | number;
  existingAssignment?: Assignment | null;
  onClose: () => void;
  onSaved: () => void;
}) {
  const toast = useToast();
  const [nurses, setNurses] = useState<Nurse[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [eligible, setEligible] = useState<EligibleNurse[]>([]);
  const [eligibilityChecked, setEligibilityChecked] = useState(false);
  const [form, setForm] = useState({
    nurse_id: existingAssignment?.nurse_id ? String(existingAssignment.nurse_id) : "",
    assignment_date: existingAssignment?.assignment_date ?? localDay(new Date()),
    start_time: existingAssignment?.start_time ?? "",
    end_time: existingAssignment?.end_time ?? "",
    shift: existingAssignment?.shift ?? "Morning",
    notes: existingAssignment?.notes ?? "",
  });

  useEffect(() => {
    get<Nurse[]>("/consultation/nurses")
      .then((ns) => setNurses(ns.filter((n) => n.is_active)))
      .catch(() => toast("Could not load nurses", "error"))
      .finally(() => setLoading(false));
  }, []);

  const hasPeriod = Boolean(form.assignment_date && form.start_time && form.end_time);
  useEffect(() => {
    if (!hasPeriod) {
      setEligible([]);
      setEligibilityChecked(false);
      return;
    }
    let active = true;
    setEligibilityChecked(false);
    get<EligibleNurse[]>(
      `/admin/nurse-eligibility?start=${encodeURIComponent(`${form.assignment_date}T${form.start_time}`)}` +
      `&end=${encodeURIComponent(`${form.assignment_date}T${form.end_time}`)}`,
    )
      .then((list) => { if (active) { setEligible(list ?? []); setEligibilityChecked(true); } })
      .catch(() => { if (active) { setEligible([]); setEligibilityChecked(true); } });
    return () => { active = false; };
  }, [form.assignment_date, form.start_time, form.end_time, hasPeriod]);

  const save = async () => {
    if (!form.nurse_id || !form.assignment_date) {
      toast("Please select a nurse and date", "error");
      return;
    }
    if (hasPeriod) {
      if (!eligibilityChecked) {
        toast("Checking nurse eligibility — please try again in a moment", "error");
        return;
      }
      if (!eligible.some((n) => String(n.id) === String(form.nurse_id))) {
        toast("The selected nurse is not eligible for this date and time (roster, leave or workload)", "error");
        return;
      }
    }
    setSaving(true);
    try {
      const body: Record<string, unknown> = {
        patient_id: patientId,
        nurse_id: Number(form.nurse_id),
        assignment_date: form.assignment_date,
        start_time: form.start_time || undefined,
        end_time: form.end_time || undefined,
        shift: form.shift || undefined,
        notes: form.notes || undefined,
      };
      if (appointmentId) body.appointment_id = appointmentId;
      if (existingAssignment) {
        await put(`/consultation/nurse-assignments/${existingAssignment.id}`, body);
        toast("Assignment updated", "success");
      } else if (appointmentId) {
        await post(`/consultation/patients/${patientId}/assign-nurse`, {
          nurse_id: Number(form.nurse_id),
          assignment_date: form.assignment_date,
          start_time: form.start_time || undefined,
          end_time: form.end_time || undefined,
          shift: form.shift || undefined,
          notes: form.notes || undefined,
        });
        toast("Nurse assigned", "success");
      } else {
        await post(`/consultation/patients/${patientId}/assign-nurse`, body);
        toast("Nurse assigned", "success");
      }
      onSaved();
      onClose();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Save failed", "error");
    } finally {
      setSaving(false);
    }
  };

  const cancelAssignment = async () => {
    if (!existingAssignment) return;
    if (!window.confirm("Cancel this assignment?")) return;
    setSaving(true);
    try {
      await del(`/consultation/nurse-assignments/${existingAssignment.id}`);
      toast("Assignment cancelled", "success");
      onSaved();
      onClose();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Cancel failed", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal title={existingAssignment ? "Update nurse assignment" : "Assign nurse to patient"} onClose={onClose} wide>
      <Field label="Patient">
        <input disabled value={`${patientName} (ID: ${patientId})`} />
      </Field>
      {loading ? <Spinner /> : nurses.length === 0 ? (
        <EmptyState title="No active nurses" body="No active nurses available for assignment." />
      ) : (
        <Field label="Nurse">
          <select value={form.nurse_id} onChange={(e) => setForm({ ...form, nurse_id: e.target.value })}>
            <option value="">Select nurse</option>
            {nurses.map((n) => (
              <option key={n.id} value={n.id}>{n.full_name} ({n.nurse_id}){n.ward ? ` — ${n.ward}` : ""}</option>
            ))}
          </select>
        </Field>
      )}
      {hasPeriod && eligible.length > 0 && (
        <p className="muted small mb-4">
          Eligible for this period: {eligible.map((n) => n.full_name).join(", ")}
        </p>
      )}
      <div className="grid cols-3">
        <Field label="Assignment date">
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
      <Field label="Reason / care instructions">
        <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} rows={3} placeholder="e.g. Monitor vitals every 4 hours…" />
      </Field>
      <div className="row mt-4" style={{ justifyContent: "flex-end", gap: 8 }}>
        {existingAssignment && (
          <button className="btn btn-danger sm" onClick={cancelAssignment} disabled={saving}>Cancel assignment</button>
        )}
        <button className="btn btn-secondary" onClick={onClose} disabled={saving}>Close</button>
        <button className="btn btn-primary" onClick={save} disabled={saving || !form.nurse_id || !form.assignment_date}>
          {saving ? "Saving…" : "Save"}
        </button>
      </div>
    </Modal>
  );
}