/** Authenticated shell: premium sidebar nav by role, glass topbar, notification dropdown. */
import { useEffect, useRef, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Bell,
  Building2,
  CalendarCheck,
  ClipboardList,
  FileText,
  FlaskConical,
  HeartPulse,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Pill,
  Receipt,
  Settings,
  Stethoscope,
  Sun,
  Syringe,
  TestTubes,
  TrendingUp,
  Users,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { get, post } from "../lib/api";
import { ROLE_LABELS, useAuth, useTheme } from "../lib/store";
import { Avatar } from "./ui";
import { Logo } from "./Logo";
import { ChatWidget } from "./ChatWidget";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

const NAV: Record<string, NavItem[]> = {
  PATIENT: [
    { to: "/patient", label: "Dashboard", icon: LayoutDashboard },
    { to: "/patient/book", label: "Book appointment", icon: CalendarCheck },
    { to: "/patient/appointments", label: "My appointments", icon: ClipboardList },
    { to: "/patient/records", label: "My records", icon: FileText },
    { to: "/patient/history", label: "Medical history", icon: History },
    { to: "/patient/vitals-trends", label: "Vitals trends", icon: TrendingUp },
    { to: "/patient/prescriptions", label: "Prescriptions", icon: Pill },
    { to: "/patient/bills", label: "My bills", icon: Receipt },
  ],
  DOCTOR: [
    { to: "/doctor", label: "Today's queue", icon: Stethoscope },
    { to: "/doctor/patients", label: "My patients", icon: Users },
    { to: "/analytics", label: "Analytics", icon: TrendingUp },
  ],
  NURSE: [
    { to: "/nurse", label: "Ward assignments", icon: ClipboardList },
    { to: "/nurse/vitals", label: "Record vitals", icon: Syringe },
    { to: "/nurse/care-records", label: "Care records", icon: HeartPulse },
  ],
  PHARMACIST: [
    { to: "/pharmacy", label: "Dispensing queue", icon: Pill },
    { to: "/pharmacy/inventory", label: "Inventory", icon: TestTubes },
    { to: "/pharmacy/alerts", label: "Stock alerts", icon: FlaskConical },
  ],
  ADMIN: [
    { to: "/admin", label: "Dashboard", icon: LayoutDashboard },
    { to: "/admin/users", label: "Users", icon: Users },
    { to: "/admin/departments", label: "Departments", icon: Building2 },
    { to: "/admin/audit", label: "Audit logs", icon: History },
    { to: "/admin/doctor-scheduling", label: "Doctor scheduling", icon: CalendarCheck },
    { to: "/admin/nurse-scheduling", label: "Nurse scheduling", icon: ClipboardList },
    { to: "/admin/ml-analysis", label: "ML analysis", icon: FlaskConical },
    { to: "/analytics", label: "Analytics", icon: TrendingUp },
    { to: "/admin/settings", label: "Settings", icon: Settings },
  ],
};

interface Notif {
  id: number;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { session, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [notifs, setNotifs] = useState<Notif[]>([]);
  const [open, setOpen] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const role = session?.role ?? "PATIENT";
  const bellRef = useRef<HTMLDivElement>(null);

  const loadNotifs = async () => {
    try {
      const data = await get<{ items: Notif[] }>("/notifications?limit=20");
      setNotifs(data.items);
    } catch {
      /* non-fatal */
    }
  };

  useEffect(() => {
    loadNotifs();
    const t = setInterval(loadNotifs, 30000);
    return () => clearInterval(t);
  }, []);

  // Close notification dropdown on outside click / Escape
  useEffect(() => {
    if (!open) return;
    const onDoc = (e: MouseEvent) => {
      if (bellRef.current && !bellRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onEsc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onEsc);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onEsc);
    };
  }, [open]);

  // Close the mobile drawer whenever the location changes
  const pathname = useLocation().pathname;
  useEffect(() => setDrawer(false), [pathname]);

  const unread = notifs.filter((n) => !n.is_read).length;

  const markAllRead = async () => {
    await post("/notifications/mark-read", { all: true });
    await loadNotifs();
    setOpen(false);
  };

  return (
    <div className="shell">
      {drawer && <div className="scrim" onClick={() => setDrawer(false)} aria-hidden />}
      <aside className={`sidebar ${drawer ? "open" : ""}`}>
        <div className="brand">
          <Logo size={40} />
          <div className="brand-text" style={{ minWidth: 0 }}>
            Vighnaharta HMS
            <span>Multispeciality Hospital</span>
          </div>
          <button
            className="icon-btn drawer-toggle"
            style={{ marginLeft: "auto", background: "transparent", borderColor: "transparent", color: "#fff" }}
            onClick={() => setDrawer(false)}
            aria-label="Close menu"
          >
            <X size={18} />
          </button>
        </div>
        <nav aria-label="Main">
          <div className="nav-label">Menu</div>
          {(NAV[role] ?? []).map((item) => (
            <NavLink key={item.to} to={item.to} end={item.to.split("/").length === 2}>
              <item.icon className="nav-ico" size={18} strokeWidth={2} aria-hidden />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="foot">
          <div className="user-chip" style={{ marginBottom: 10 }}>
            <Avatar name={session?.full_name} size="sm" />
            <div style={{ minWidth: 0 }}>
              <div style={{ color: "#EAF6F5", fontWeight: 600, fontSize: 12.5 }}>{session?.full_name}</div>
              <div>{ROLE_LABELS[role]}</div>
            </div>
          </div>
          <button
            className="btn btn-secondary sm"
            style={{ width: "100%" }}
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            <LogOut size={14} aria-hidden /> Sign out
          </button>
        </div>
      </aside>

      <div className="main">
        <header className="topbar">
          <button className="icon-btn drawer-toggle" onClick={() => setDrawer(true)} aria-label="Open menu">
            <Menu size={18} />
          </button>
          <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
            <strong className="user-name">{session?.full_name}</strong>
            <span className="badge role hide-sm">{ROLE_LABELS[role]}</span>
          </div>
          <div className="who">
            <button
              className="icon-btn"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              title={theme === "dark" ? "Light mode" : "Dark mode"}
            >
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <div ref={bellRef} style={{ position: "relative" }}>
              <button
                className="icon-btn"
                onClick={() => setOpen((v) => !v)}
                aria-label={`Notifications${unread > 0 ? ` (${unread} unread)` : ""}`}
                aria-expanded={open}
              >
                <Bell size={18} />
                {unread > 0 && <span className="count">{unread > 9 ? "9+" : unread}</span>}
              </button>
              {open && (
                <div className="dropdown" role="dialog" aria-label="Notifications">
                  <div className="dd-head">
                    <strong>Notifications</strong>
                    <button className="btn btn-ghost sm" onClick={markAllRead}>
                      Mark all read
                    </button>
                  </div>
                  <div className="dd-body">
                    {notifs.length === 0 && (
                      <p className="muted small" style={{ padding: "10px 8px" }}>
                        You're all caught up.
                      </p>
                    )}
                    {notifs.map((n) => (
                      <div key={n.id} className={`notif-item ${n.is_read ? "" : "unread"}`}>
                        <span className="n-ico" aria-hidden>
                          <Bell size={15} />
                        </span>
                        <div style={{ minWidth: 0 }}>
                          <div className="n-title">{n.title}</div>
                          <div className="n-body">{n.body}</div>
                          <div className="n-time">{new Date(n.created_at).toLocaleString()}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <Avatar name={session?.full_name} />
          </div>
        </header>
        <main className="content">{children}</main>
      </div>

      {role === "PATIENT" && <ChatWidget />}
    </div>
  );
}
