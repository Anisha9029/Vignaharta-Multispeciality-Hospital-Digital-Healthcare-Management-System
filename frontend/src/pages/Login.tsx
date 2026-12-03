import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Eye, EyeOff, HeartPulse, Lock, Moon, ShieldCheck, Sparkles, Sun, User } from "lucide-react";
import { post, type AuthSession } from "../lib/api";
import { useAuth, useTheme } from "../lib/store";
import { Field, useToast } from "../components/ui";
import { Logo } from "../components/Logo";

const HOME_BY_ROLE: Record<string, string> = {
  PATIENT: "/patient",
  DOCTOR: "/doctor",
  NURSE: "/nurse",
  PHARMACIST: "/pharmacy",
  ADMIN: "/admin",
};

/** Demo identifiers only — passwords are never bundled with the frontend. */
const DEMO = [
  { id: "admin", label: "Administrator" },
  { id: "doctor1", label: "Doctor 1" },
  { id: "doctor2", label: "Doctor 2" },
  { id: "nurse1", label: "Nurse 1" },
  { id: "nurse2", label: "Nurse 2" },
  { id: "patient1", label: "Patient" },
  { id: "pharma1", label: "Pharmacist" },
];

/** ECG waveform path (seamlessly repeatable band). */
const ECG_PATH =
  "M0 40 H60 l8 -18 l8 36 l8 -52 l8 46 l8 -12 l6 0 H180 l8 -18 l8 36 l8 -52 l8 46 l8 -12 l6 0 H300 l8 -18 l8 36 l8 -52 l8 46 l8 -12 l6 0 H420 l8 -18 l8 36 l8 -52 l8 46 l8 -12 l6 0 H540 V80 H0 Z";

export function LoginPage() {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const login = useAuth((s) => s.login);
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const toast = useToast();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const out = await post<AuthSession>("/auth/login", { identifier, password });
      login(out);
      toast(`Welcome back, ${out.full_name}`, "success");
      navigate(HOME_BY_ROLE[out.role] ?? "/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      {/* ---------- Left: immersive brand hero ---------- */}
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
            Care that flows. <br />
            <span className="grad">Intelligently connected.</span>
          </h2>
          <p className="hero-sub">
            One secure workspace for patients, doctors, nurses and pharmacists — appointments, records,
            prescriptions, vitals and analytics in real time.
          </p>

          <div className="hero-points">
            <div className="hero-point">
              <span className="tick">
                <ShieldCheck size={14} />
              </span>
              Role-based access with full audit trail on every record
            </div>
            <div className="hero-point">
              <span className="tick">
                <HeartPulse size={14} />
              </span>
              Live vitals, prescriptions and dispensing — end to end
            </div>
            <div className="hero-point">
              <span className="tick">
                <Sparkles size={14} />
              </span>
              No-show risk prediction &amp; hospital analytics built in
            </div>
          </div>
        </div>

        {/* Floating glass chips */}
        <div className="float-chip chip-1">
          <span className="dot" /> Vitals synced
        </div>
        <div className="float-chip chip-2">
          <span className="dot" /> 24×7 emergency
        </div>
        <div className="float-chip chip-3">
          <span className="dot" /> Records encrypted
        </div>

        {/* Animated ECG band */}
        <div className="ecg-band">
          <svg viewBox="0 0 540 80" preserveAspectRatio="none">
            <path d={ECG_PATH} />
          </svg>
        </div>

        <div className="hero-foot">
          <span>© 2026 Vighnaharta HMS</span>
          <span>· Runs 100% locally</span>
          <span>· Decision support only</span>
        </div>
      </section>
      {/* ---------- Right: sign-in panel ---------- */}
      <section className="auth-side">
        <div style={{ display: "flex", justifyContent: "flex-end", width: "100%", maxWidth: 480 }}>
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
        <form className="auth-card" onSubmit={submit}>
          <div className="row mb-4" style={{ gap: 12, flexWrap: "nowrap" }}>
            <Logo size={44} />
            <div>
              <h1 style={{ margin: 0 }}>Welcome back</h1>
              <p className="muted small" style={{ margin: 0 }}>
                Sign in to your secure hospital workspace
              </p>
            </div>
          </div>

          <Field label="Username, email or mobile" error={error}>
            <div style={{ position: "relative" }}>
              <User
                size={16}
                aria-hidden
                style={{ position: "absolute", left: 13, top: "50%", transform: "translateY(-50%)", color: "#93A7B4", pointerEvents: "none" }}
              />
              <input
                style={{ paddingLeft: 38 }}
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                autoComplete="username"
                placeholder="e.g. patient.ravi"
                required
              />
            </div>
          </Field>

          <Field label="Password">
            <div style={{ position: "relative" }}>
              <Lock
                size={16}
                aria-hidden
                style={{ position: "absolute", left: 13, top: "50%", transform: "translateY(-50%)", color: "#93A7B4", pointerEvents: "none" }}
              />
              <input
                style={{ paddingLeft: 38, paddingRight: 42 }}
                type={showPw ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                onClick={() => setShowPw((v) => !v)}
                aria-label={showPw ? "Hide password" : "Show password"}
                style={{
                  position: "absolute",
                  right: 6,
                  top: "50%",
                  transform: "translateY(-50%)",
                  background: "none",
                  border: "none",
                  cursor: "pointer",
                  color: "#5F7787",
                  padding: 6,
                  display: "grid",
                  placeItems: "center",
                }}
              >
                {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </Field>

          <button className="btn btn-primary" style={{ width: "100%", marginTop: 6 }} disabled={busy}>
            {busy ? "Signing in…" : (
              <>
                Sign in <ArrowRight size={16} aria-hidden />
              </>
            )}
          </button>

          <div className="divider">explore with a demo account</div>

          <div className="cred-grid">
            {DEMO.map((d) => (
              <button
                key={d.id}
                type="button"
                className="cred-pill"
                onClick={() => {
                  setIdentifier(d.id);
                  setError("");
                }}
              >
                <b>{d.label}</b>
                <span>{d.id}</span>
              </button>
            ))}
          </div>

          <p className="small mt-4" style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
            <Link to="/register">Create patient account</Link>
            <Link
              to="/login"
              onClick={(e) => {
                e.preventDefault();
                alert("Ask your administrator to reset your password.");
              }}
            >
              Forgot password?
            </Link>
          </p>

          <p className="small muted" style={{ marginTop: 12, display: "flex", gap: 7, alignItems: "flex-start" }}>
            <CheckCircle2 size={14} style={{ flexShrink: 0, marginTop: 2, color: "var(--teal-600)" }} aria-hidden />
            Demo identifiers are preloaded locally; ask your administrator for the current password.
          </p>
        </form>
      </section>
    </div>
  );
}
