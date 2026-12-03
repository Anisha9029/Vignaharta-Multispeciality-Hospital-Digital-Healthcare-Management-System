/** Shared design-system components (DASHBOARD_SPEC §2) — premium edition. */
import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { FileSearch } from "lucide-react";

/* ---------- Toasts ---------- */
type Toast = { id: number; message: string; kind: "info" | "error" | "success" };
const ToastContext = createContext<(message: string, kind?: Toast["kind"]) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((message: string, kind: Toast["kind"] = "info") => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t, { id, message, kind }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4200);
  }, []);
  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.kind}`}>
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);

/* ---------- KPI ---------- */
export function KpiCard({ label, value, delta, tone }: { label: string; value: ReactNode; delta?: string; tone?: "up" | "down" }) {
  return (
    <div className="card kpi">
      <span className="label">{label}</span>
      <span className="value">{value}</span>
      {delta && <span className={`delta ${tone ?? "up"}`}>{delta}</span>}
    </div>
  );
}

/* ---------- Badge ---------- */
export function StatusBadge({ status }: { status: string | null | undefined }) {
  const value = status ?? "—";
  const cls = value.toLowerCase().replace(/\s+/g, "_");
  return <span className={`badge ${cls}`}>{value.replace(/_/g, " ")}</span>;
}

/* ---------- Field ---------- */
export function Field({
  label,
  error,
  hint,
  children,
}: {
  label: string;
  error?: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <div className="field">
      <label>{label}</label>
      {children}
      {hint && !error && <span className="hint">{hint}</span>}
      {error && <span className="error">{error}</span>}
    </div>
  );
}

/* ---------- Modal ---------- */
export function Modal({
  title,
  onClose,
  children,
  wide,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <div className="modal-backdrop" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal ${wide ? "wide" : ""}`} role="dialog" aria-label={title}>
        <div className="row between mb-4">
          <h2 style={{ margin: 0 }}>{title}</h2>
          <button className="btn btn-secondary sm" onClick={onClose} aria-label="Close">
            Close
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

/* ---------- Table helpers ---------- */
export function DataTable<T extends object>({
  columns,
  rows,
  keyOf,
  onRowClick,
  empty,
}: {
  columns: { key: string; label: string; render?: (row: T) => ReactNode }[];
  rows: T[];
  keyOf: (row: T) => string | number;
  onRowClick?: (row: T) => void;
  empty?: string;
}) {
  if (rows.length === 0) {
    return (
      <div className="empty">
        <strong>{empty?.split(".")[0] ?? "Nothing here yet"}</strong>
        {empty ?? ""}
      </div>
    );
  }
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={keyOf(row)}
              className={onRowClick ? "clickable" : undefined}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
            >
              {columns.map((c) => (
                <td key={c.key}>{c.render ? c.render(row) : String((row as Record<string, unknown>)[c.key] ?? "")}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ---------- Empty / Loading ---------- */
export function EmptyState({ title, body, icon }: { title: string; body?: string; icon?: ReactNode }) {
  return (
    <div className="empty">
      <div className="empty-ico" aria-hidden>
        {icon ?? <FileSearch size={24} />}
      </div>
      <strong>{title}</strong>
      {body}
    </div>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="empty" role="status" aria-live="polite">
      <span className="spinner" aria-hidden />
      <div className="mt-4" style={{ display: "block" }}>
        {label}
      </div>
    </div>
  );
}

/* ---------- Skeleton loaders ---------- */
export function Skeleton({ w, h, className }: { w?: number | string; h?: number | string; className?: string }) {
  return (
    <span
      className={`skeleton ${className ?? ""}`}
      style={{ display: "block", width: w ?? "100%", height: h ?? 12 }}
      aria-hidden
    />
  );
}

export function SkeletonCards({ count = 4 }: { count?: number }) {
  return (
    <div className="grid cols-4 stagger" aria-hidden>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="skeleton block" />
      ))}
    </div>
  );
}

/* ---------- Page header ---------- */
export function PageHeader({
  title,
  sub,
  actions,
  breadcrumb,
}: {
  title: string;
  sub?: string;
  actions?: ReactNode;
  breadcrumb?: ReactNode;
}) {
  return (
    <div className="page-enter">
      {breadcrumb}
      <div className="page-header">
        <div className="titles">
          <h1>{title}</h1>
          {sub && <span className="sub">{sub}</span>}
        </div>
        {actions && <div className="actions">{actions}</div>}
      </div>
    </div>
  );
}

/* ---------- Stat card (icon + value) ---------- */
export type StatTone = "brand" | "ok" | "warn" | "danger" | "info";

export function StatCard({
  label,
  value,
  sub,
  icon,
  tone = "brand",
}: {
  label: string;
  value: ReactNode;
  sub?: string;
  icon?: LucideIcon;
  tone?: StatTone;
}) {
  const toneCls = tone === "brand" ? "" : ` ${tone}`;
  const Icon = icon;
  return (
    <div className="card stat-card">
      {Icon && (
        <div className={`ico-chip${toneCls}`} aria-hidden>
          <Icon size={22} strokeWidth={2} />
        </div>
      )}
      <div className="body">
        <span className="label">{label}</span>
        <span className="value">{value}</span>
        {sub && <span className="sub">{sub}</span>}
      </div>
    </div>
  );
}

/* ---------- Avatar ---------- */
export function Avatar({ name, size = "md" }: { name?: string; size?: "sm" | "md" | "lg" }) {
  const initials = (name ?? "?")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");
  return (
    <span className={`avatar ${size === "md" ? "" : size}`} aria-hidden>
      {initials || "?"}
    </span>
  );
}

/* ---------- Section title ---------- */
export function SectionTitle({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="section-title">
      <span className="bar" aria-hidden />
      <h2>{children}</h2>
      {action && <div style={{ marginLeft: "auto" }}>{action}</div>}
    </div>
  );
}
