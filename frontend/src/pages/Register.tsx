import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CalendarCheck, FileText, Moon, ShieldCheck, Sun } from "lucide-react";
import { post } from "../lib/api";
import { useTheme } from "../lib/store";
import { Field, useToast } from "../components/ui";
import { Logo } from "../components/Logo";

export function RegisterPage() {
  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    mobile: "",
    password: "",
    address: "",
    gender: "",
    blood_group: "",
    consent: false,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const toast = useToast();

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.type === "checkbox" ? (e.target as HTMLInputElement).checked : e.target.value }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const out = await post<{ patient_id: string }>("/auth/register/patient", {
        ...form,
        email: form.email || null,
        mobile: form.mobile || null,
      });
      toast(`Registered! Your patient ID is ${out.patient_id}`, "success");
      navigate("/login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      <section className="auth-hero" aria-hidden>
        <div className="hero-brand">
          <Logo size={46} />
          <div>
            <div className="brand-name">Vighnaharta Multispeciality Hospital</div>
            <div className="brand-sub">Rahuri · Digital Health Platform</div>
          </div>
        </div>

        <div>
          <h2>
            Join your <br />
            <span className="grad">care journey here.</span>
          </h2>
          <p className="hero-sub">
            Create your patient account to book appointments, view prescriptions, download reports and track
            vitals — all in one place.
          </p>
          <div className="hero-points">
            <div className="hero-point">
              <span className="tick">
                <CalendarCheck size={14} />
              </span>
              Book appointments with live slot availability
            </div>
            <div className="hero-point">
              <span className="tick">
                <FileText size={14} />
              </span>
              Your records, prescriptions and lab reports in one vault
            </div>
            <div className="hero-point">
              <span className="tick">
                <ShieldCheck size={14} />
              </span>
              Staff accounts are created by hospital administrators
            </div>
          </div>
        </div>

        <div className="float-chip chip-1">
          <span className="dot" /> Free registration
        </div>
        <div className="float-chip chip-3">
          <span className="dot" /> Data stays local
        </div>

        <div className="hero-foot">
          <span>© 2026 Vighnaharta HMS</span>
          <span>· Runs 100% locally</span>
        </div>
      </section>

      <section className="auth-side">
        <div style={{ display: "flex", justifyContent: "flex-end", width: "100%", maxWidth: 560 }}>
          <button
            type="button"
            className="icon-btn"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            title={theme === "dark" ? "Light mode" : "Dark mode"}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>
        <form className="auth-card" onSubmit={submit} style={{ maxWidth: 560 }}>
          <div className="row mb-4" style={{ gap: 12, flexWrap: "nowrap" }}>
            <Logo size={44} />
            <div>
              <h1 style={{ margin: 0 }}>Patient registration</h1>
              <p className="muted small" style={{ margin: 0 }}>
                Only patients can self-register. Staff accounts are created by an administrator.
              </p>
            </div>
          </div>
        <Field label="Full name" error={error}>
          <input value={form.full_name} onChange={set("full_name")} required minLength={2} />
        </Field>
        <Field label="Username">
          <input value={form.username} onChange={set("username")} required minLength={3} />
        </Field>
        <div className="row">
          <div style={{ flex: 1 }}>
            <Field label="Email (optional)">
              <input type="email" value={form.email} onChange={set("email")} />
            </Field>
          </div>
          <div style={{ flex: 1 }}>
            <Field label="Mobile (optional)">
              <input value={form.mobile} onChange={set("mobile")} pattern="^\+?[0-9]{7,15}$" />
            </Field>
          </div>
        </div>
        <div className="row">
          <div style={{ flex: 1 }}>
            <Field label="Gender" hint="Optional">
              <select value={form.gender} onChange={set("gender")}>
                <option value="">—</option>
                <option>Male</option>
                <option>Female</option>
                <option>Other</option>
              </select>
            </Field>
          </div>
          <div style={{ flex: 1 }}>
            <Field label="Blood group" hint="Optional">
              <select value={form.blood_group} onChange={set("blood_group")}>
                <option value="">—</option>
                {["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"].map((b) => (
                  <option key={b}>{b}</option>
                ))}
              </select>
            </Field>
          </div>
        </div>
        <Field label="Address" hint="Optional">
          <input value={form.address} onChange={set("address")} />
        </Field>
        <Field label="Password" hint="Min 8 chars with upper, lower, digit and symbol.">
          <input type="password" value={form.password} onChange={set("password")} required minLength={8} autoComplete="new-password" />
        </Field>
        <label className="row small" style={{ marginBottom: 12 }}>
          <input type="checkbox" checked={form.consent} onChange={set("consent")} required />
          I consent to the hospital storing my information for care purposes.
        </label>
        <button className="btn btn-primary" style={{ width: "100%" }} disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </button>
        <p className="small mt-4">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
        </form>
      </section>
    </div>
  );
}
