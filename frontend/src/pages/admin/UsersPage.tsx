import { useEffect, useState } from "react";
import { del, get, post } from "../../lib/api";
import { PageHeader, Spinner, useToast } from "../../components/ui";

interface UserRow {
  id: number;
  public_id: string;
  full_name: string;
  username: string;
  email?: string;
  mobile?: string;
  role: string;
  is_active: boolean;
  last_login_at?: string;
}

const ROLES = ["", "PATIENT", "DOCTOR", "NURSE", "PHARMACIST", "ADMIN"];
const CREATE_ROLES = ["PATIENT", "DOCTOR", "NURSE", "PHARMACIST", "ADMIN"];

const EMPTY_FORM = {
  full_name: "",
  username: "",
  email: "",
  mobile: "",
  password: "",
  role: "DOCTOR",
  specialization: "",
  department_id: "",
  ward: "",
  shift: "",
};

export function UsersPage() {
  const [rows, setRows] = useState<UserRow[] | null>(null);
  const [role, setRole] = useState("");
  const [search, setSearch] = useState("");
  const [pwFor, setPwFor] = useState<UserRow | null>(null);
  const [newPw, setNewPw] = useState("");
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [departments, setDepartments] = useState<{ id: number; name: string }[]>([]);
  const [saving, setSaving] = useState(false);
  const [delFor, setDelFor] = useState<UserRow | null>(null);
  const [deleting, setDeleting] = useState(false);
  const toast = useToast();

  const set = (k: keyof typeof EMPTY_FORM) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const load = async () => {
    try {
      const qs = new URLSearchParams();
      if (role) qs.set("role", role);
      if (search) qs.set("search", search);
      setRows(await get<UserRow[]>(`/admin/users?${qs.toString()}`));
    } catch {
      toast("Could not load users", "error");
      setRows([]);
    }
  };

  useEffect(() => {
    load();
  }, [role]);

  useEffect(() => {
    get<{ id: number; name: string }[]>("/admin/departments")
      .then((d) => setDepartments(d))
      .catch(() => setDepartments([]));
  }, []);

  const openAdd = () => {
    setForm({ ...EMPTY_FORM });
    setShowAdd(true);
  };

  const createUser = async () => {
    setSaving(true);
    try {
      const body: Record<string, unknown> = {
        full_name: form.full_name.trim(),
        username: form.username.trim(),
        password: form.password,
        role: form.role,
      };
      if (form.email.trim()) body.email = form.email.trim();
      if (form.mobile.trim()) body.mobile = form.mobile.trim();
      if (form.role === "DOCTOR") {
        if (form.specialization.trim()) body.specialization = form.specialization.trim();
        if (form.department_id) body.department_id = Number(form.department_id);
      }
      if (form.role === "NURSE") {
        if (form.ward.trim()) body.ward = form.ward.trim();
        if (form.shift.trim()) body.shift = form.shift.trim();
      }
      const created = await post<UserRow>("/admin/users", body);
      toast(
        form.role === "DOCTOR"
          ? `Created ${created.public_id} — ${created.full_name}. Default weekday schedule added; adjust it in Doctor Scheduling.`
          : `Created ${created.public_id} — ${created.full_name}`,
        "success",
      );
      setShowAdd(false);
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create user", "error");
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!delFor) return;
    setDeleting(true);
    try {
      await del(`/admin/users/${delFor.id}`);
      toast(`Deleted ${delFor.username}`, "success");
      setDelFor(null);
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not delete user", "error");
    } finally {
      setDeleting(false);
    }
  };

  const toggle = async (u: UserRow) => {
    try {
      await post(`/admin/users/${u.id}/toggle-active`, {});
      toast(u.is_active ? "Deactivated" : "Activated", "success");
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Failed", "error");
    }
  };

  const resetPw = async () => {
    if (!pwFor) return;
    try {
      await post(`/admin/users/${pwFor.id}/reset-password`, { new_password: newPw });
      toast("Password reset", "success");
      setPwFor(null);
      setNewPw("");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Failed", "error");
    }
  };

  if (rows === null) return <Spinner label="Loading users…" />;

  return (
    <>
      <PageHeader
        title="User management"
        sub="Create, deactivate and manage hospital staff accounts"
        actions={
          <div className="row">
            <input
              placeholder="Search name…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
              style={{ padding: "8px 11px", border: "1px solid var(--border)", borderRadius: 6 }}
            />
            <select value={role} onChange={(e) => setRole(e.target.value)} style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}>
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {r || "All roles"}
                </option>
              ))}
            </select>
            <button className="btn btn-secondary sm" onClick={load}>
              Search
            </button>
            <button className="btn btn-primary sm" onClick={openAdd}>
              + Add user
            </button>
          </div>
        }
      />

      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>Name</th>
                <th>Username</th>
                <th>Contact</th>
                <th>Role</th>
                <th>Status</th>
                <th>Last login</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.id}>
                  <td>{u.full_name}</td>
                  <td className="muted">{u.username}</td>
                  <td className="muted small">
                    {u.email}
                    <br />
                    {u.mobile}
                  </td>
                  <td>
                    <span className="badge role">{u.role}</span>
                  </td>
                  <td>{u.is_active ? <span className="badge active">Active</span> : <span className="badge cancelled">Disabled</span>}</td>
                  <td className="small muted nowrap">{u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "—"}</td>
                  <td className="nowrap">
                    <button className="btn btn-secondary sm" onClick={() => toggle(u)}>
                      {u.is_active ? "Disable" : "Enable"}
                    </button>{" "}
                    <button
                      className="btn btn-secondary sm"
                      onClick={() => {
                        setPwFor(u);
                        setNewPw("");
                      }}
                    >
                      Reset password
                    </button>{" "}
                    <button className="btn btn-secondary sm danger" onClick={() => setDelFor(u)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {pwFor && (
        <div className="modal-backdrop" onClick={(e) => e.target === e.currentTarget && setPwFor(null)}>
          <div className="modal" style={{ maxWidth: 440 }}>
            <h2>Reset password</h2>
            <p className="muted">
              Set a new password for <strong>{pwFor.full_name}</strong> (@{pwFor.username}). The user must sign in with it
              on their next login.
            </p>
            <div className="field">
              <label>New password *</label>
              <input
                type="text"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                placeholder="Min 8 chars, upper/lower/digit/symbol"
                autoComplete="new-password"
              />
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-secondary" onClick={() => setPwFor(null)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={resetPw} disabled={newPw.length < 8}>
                Reset password
              </button>
            </div>
          </div>
        </div>
      )}

      {delFor && (
        <div className="modal-backdrop" onClick={(e) => e.target === e.currentTarget && setDelFor(null)}>
          <div className="modal" style={{ maxWidth: 440 }}>
            <h2>Delete user?</h2>
            <p className="muted">
              Permanently remove <strong>{delFor.full_name}</strong> (@{delFor.username}, {delFor.role})? This cannot be
              undone. Users with appointments, prescriptions or other history cannot be deleted — disable them instead.
            </p>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-secondary" onClick={() => setDelFor(null)} disabled={deleting}>
                Cancel
              </button>
              <button className="btn btn-primary danger" onClick={confirmDelete} disabled={deleting}>
                {deleting ? "Deleting…" : "Delete permanently"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showAdd && (
        <div className="modal-backdrop" onClick={(e) => e.target === e.currentTarget && setShowAdd(false)}>
          <div className="modal" style={{ maxWidth: 560 }}>
            <h2>Add user</h2>
            <div className="grid cols-2" style={{ gap: 12 }}>
              <div className="field">
                <label>Full name *</label>
                <input value={form.full_name} onChange={set("full_name")} placeholder="Dr. Jane Patil" autoComplete="off" />
              </div>
              <div className="field">
                <label>Username *</label>
                <input value={form.username} onChange={set("username")} placeholder="dr.jane" autoComplete="off" />
              </div>
              <div className="field">
                <label>Email</label>
                <input type="email" value={form.email} onChange={set("email")} placeholder="jane@vmh.local" autoComplete="off" />
              </div>
              <div className="field">
                <label>Mobile</label>
                <input value={form.mobile} onChange={set("mobile")} placeholder="9876543210" autoComplete="off" />
              </div>
              <div className="field">
                <label>Password *</label>
                <input
                  type="password"
                  value={form.password}
                  onChange={set("password")}
                  placeholder="Min 8 chars, upper/lower/digit/symbol"
                  autoComplete="new-password"
                />
              </div>
              <div className="field">
                <label>Role *</label>
                <select value={form.role} onChange={set("role")}>
                  {CREATE_ROLES.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>
              {form.role === "DOCTOR" && (
                <>
                  <div className="field">
                    <label>Specialization</label>
                    <input value={form.specialization} onChange={set("specialization")} placeholder="Cardiology" />
                  </div>
                  <div className="field">
                    <label>Department</label>
                    <select value={form.department_id} onChange={set("department_id")}>
                      <option value="">— None —</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name}
                        </option>
                      ))}
                    </select>
                    <p className="muted small" style={{ marginTop: 4 }}>
                      A default weekday MORNING schedule is created automatically so the doctor is
                      bookable. Change it in Admin → Doctor Scheduling.
                    </p>
                  </div>
                </>
              )}
              {form.role === "NURSE" && (
                <>
                  <div className="field">
                    <label>Ward</label>
                    <input value={form.ward} onChange={set("ward")} placeholder="General Ward" />
                  </div>
                  <div className="field">
                    <label>Shift</label>
                    <input value={form.shift} onChange={set("shift")} placeholder="Morning" />
                  </div>
                </>
              )}
            </div>
            <div className="row" style={{ justifyContent: "flex-end", marginTop: 8 }}>
              <button className="btn btn-secondary" onClick={() => setShowAdd(false)} disabled={saving}>
                Cancel
              </button>
              <button
                className="btn btn-primary"
                onClick={createUser}
                disabled={saving || !form.full_name.trim() || !form.username.trim() || form.password.length < 8}
              >
                {saving ? "Creating…" : "Create user"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
