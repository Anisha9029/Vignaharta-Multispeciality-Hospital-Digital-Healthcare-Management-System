import { useEffect, useState } from "react";
import { Building2, Pencil, Plus, Trash2 } from "lucide-react";
import { del, get, post, put } from "../../lib/api";
import { EmptyState, Field, Modal, PageHeader, Spinner, StatusBadge, useToast } from "../../components/ui";

interface Department {
  id: number;
  name: string;
  description?: string | null;
  is_active: boolean;
  doctor_count: number;
  head_doctor_id?: number | null;
  head_doctor?: { id: number; full_name: string } | null;
}

interface Doctor {
  id: number;
  full_name: string;
  doctor_id: string;
  department_id: number | null;
  is_available: boolean;
}

const emptyForm = () => ({ name: "", description: "", is_active: true, head_doctor_id: "" });

export function DepartmentsPage() {
  const [departments, setDepartments] = useState<Department[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [form, setForm] = useState(emptyForm());
  const [editing, setEditing] = useState<Department | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [deleting, setDeleting] = useState<Department | null>(null);
  const [reassignTo, setReassignTo] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const toast = useToast();

  const load = async () => {
    try {
      const [depts, docList] = await Promise.all([
        get<Department[]>("/admin/departments?include_inactive=true"),
        get<Doctor[]>("/admin/doctors"),
      ]);
      setDepartments(depts);
      setDoctors(docList);
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not load departments", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openEdit = (dept: Department) => {
    setEditing(dept);
    setShowForm(true);
    setForm({
      name: dept.name,
      description: dept.description ?? "",
      is_active: dept.is_active,
      head_doctor_id: dept.head_doctor_id ? String(dept.head_doctor_id) : "",
    });
  };

  const save = async () => {
    if (!form.name.trim()) {
      toast("Department name is required", "error");
      return;
    }
    setBusy(true);
    try {
      const body = {
        name: form.name.trim(),
        description: form.description.trim() || null,
        is_active: form.is_active,
        head_doctor_id: form.head_doctor_id ? Number(form.head_doctor_id) : null,
      };
      if (editing) await put(`/admin/departments/${editing.id}`, body);
      else await post("/admin/departments", body);
      toast(editing ? "Department updated" : "Department created", "success");
      setEditing(null);
      setShowForm(false);
      setForm(emptyForm());
      await load();
    } catch (error) {
      toast(error instanceof Error ? error.message : "Save failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!deleting) return;
    if (deleting.doctor_count > 0 && !reassignTo) {
      toast("Choose a department to reassign doctors and appointments to", "error");
      return;
    }
    setBusy(true);
    try {
      const suffix = reassignTo ? `?reassign_to=${Number(reassignTo)}` : "";
      await del(`/admin/departments/${deleting.id}${suffix}`);
      toast("Department deleted", "success");
      setDeleting(null);
      setReassignTo("");
      await load();
    } catch (error) {
      toast(error instanceof Error ? error.message : "Delete failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Spinner label="Loading departments…" />;

  return (
    <div className="page-enter">
      <PageHeader
        title="Departments"
        sub="Create, edit, deactivate and safely delete departments"
        actions={
          <button className="btn btn-primary" onClick={() => { setEditing(null); setForm(emptyForm()); setShowForm(true); }}>
            <Plus size={16} aria-hidden /> New department
          </button>
        }
      />

      {departments.length === 0 ? (
        <EmptyState title="No departments" body="Create the first department to organise doctors." />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Department</th>
                  <th>Description</th>
                  <th>Head</th>
                  <th>Active doctors</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {departments.map((dept) => (
                  <tr key={dept.id}>
                    <td><b>{dept.name}</b></td>
                    <td className="muted">{dept.description ?? "—"}</td>
                    <td>{dept.head_doctor?.full_name ?? "—"}</td>
                    <td>{dept.doctor_count}</td>
                    <td><StatusBadge status={dept.is_active ? "Active" : "Inactive"} /></td>
                    <td>
                      <div className="row" style={{ gap: 6 }}>
                        <button className="btn btn-secondary sm" onClick={() => openEdit(dept)} aria-label={`Edit ${dept.name}`}>
                          <Pencil size={14} aria-hidden /> Edit
                        </button>
                        <button
                          className="btn btn-danger sm"
                          onClick={() => { setDeleting(dept); setReassignTo(""); }}
                          aria-label={`Delete ${dept.name}`}
                        >
                          <Trash2 size={14} aria-hidden /> Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {showForm && (
        <Modal title={editing ? "Edit department" : "New department"} onClose={() => setShowForm(false)}>
          <Field label="Name">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </Field>
          <Field label="Description" hint="Optional">
            <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </Field>
          <Field label="Head doctor" hint="Must be an active doctor">
            <select value={form.head_doctor_id} onChange={(e) => setForm({ ...form, head_doctor_id: e.target.value })}>
              <option value="">None</option>
              {doctors.map((doctor) => (
                <option key={doctor.id} value={doctor.id}>{doctor.full_name} ({doctor.doctor_id})</option>
              ))}
            </select>
          </Field>
          <label className="row" style={{ gap: 8, alignItems: "center" }}>
            <input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />
            Active
          </label>
          <div className="row mt-4" style={{ justifyContent: "flex-end", gap: 8 }}>
            <button className="btn btn-secondary" onClick={() => setShowForm(false)} disabled={busy}>Cancel</button>
            <button className="btn btn-primary" onClick={save} disabled={busy}>{busy ? "Saving…" : "Save"}</button>
          </div>
        </Modal>
      )}

      {deleting && (
        <Modal title={`Delete ${deleting.name}`} onClose={() => setDeleting(null)}>
          <p className="muted">
            This department has {deleting.doctor_count} active doctor(s). Deletion is blocked until
            doctors and appointments are moved to another active department.
          </p>
          <Field label="Reassign to" hint="Required when the department is in use">
            <select value={reassignTo} onChange={(e) => setReassignTo(e.target.value)}>
              <option value="">Choose department…</option>
              {departments
                .filter((d) => d.id !== deleting.id && d.is_active)
                .map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </Field>
          <div className="row mt-4" style={{ justifyContent: "flex-end", gap: 8 }}>
            <button className="btn btn-secondary" onClick={() => setDeleting(null)} disabled={busy}>Cancel</button>
            <button className="btn btn-danger" onClick={remove} disabled={busy}>
              {busy ? "Deleting…" : "Delete department"}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
