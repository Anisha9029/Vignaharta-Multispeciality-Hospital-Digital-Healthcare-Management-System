import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import { Download, RefreshCw } from "lucide-react";
import { download, get } from "../../lib/api";
import { EmptyState, KpiCard, PageHeader, Spinner, useToast } from "../../components/ui";

const PIE_COLORS = ["#0d9488", "#2563eb", "#d97706", "#dc2626", "#7c3aed", "#0891b2", "#65a30d"];

interface Department {
  id: number;
  name: string;
  doctor_count?: number;
}

export function AnalyticsPage() {
  const [days, setDays] = useState(30);
  const [departmentId, setDepartmentId] = useState<string>("");
  const [departments, setDepartments] = useState<Department[]>([]);
  const [series, setSeries] = useState<{ day: string; count: number }[]>([]);
  const [dept, setDept] = useState<{ department: string; count: number }[]>([]);
  const [noShow, setNoShow] = useState<{ no_show_rate: number; completion_rate: number; total: number } | null>(null);
  const [diagnoses, setDiagnoses] = useState<{ name: string; count: number }[]>([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const deptParam = departmentId ? `&department_id=${departmentId}` : "";
    try {
      const [s, d, n, dx] = await Promise.all([
        get<{ day: string; count: number }[]>(`/analytics/appointments-timeseries?days=${days}${deptParam}`),
        get<{ department: string; count: number }[]>(`/analytics/department-load?days=${days}${deptParam}`),
        get<{ no_show_rate: number; completion_rate: number; total: number }>(`/analytics/no-show-rate?days=${days}${deptParam}`),
        get<{ name: string; count: number }[]>(`/analytics/top-diagnoses?days=${Math.min(days * 3, 365)}&limit=7${deptParam}`),
      ]);
      setSeries(s);
      setDept(d);
      setNoShow(n);
      setDiagnoses(dx);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to load analytics";
      setError(message);
      toast(message, "error");
    } finally {
      setLoading(false);
    }
  }, [days, departmentId, toast]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    get<Department[]>("/doctors/departments")
      .then(setDepartments)
      .catch(() => setDepartments([]));
  }, []);

  const exportCsv = async () => {
    setExporting(true);
    try {
      const deptParam = departmentId ? `&department_id=${departmentId}` : "";
      await download(
        `/analytics/appointments/export?days=${days}${deptParam}`,
        `appointments-${days}d.csv`,
      );
      toast("CSV download started", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "CSV export failed", "error");
    } finally {
      setExporting(false);
    }
  };

  const hasData = series.length > 0 || dept.length > 0 || diagnoses.length > 0 || (noShow?.total ?? 0) > 0;

  return (
    <>
      <PageHeader
        title="Analytics"
        sub="Hospital performance, no-show risk and trends from real records"
        actions={
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <select
              aria-label="Time range"
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}
            >
              <option value={7}>7-day window</option>
              <option value={30}>30-day window</option>
              <option value={90}>90-day window</option>
              <option value={180}>180-day window</option>
            </select>
            <select
              aria-label="Department"
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}
            >
              <option value="">All departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
            <button className="btn btn-secondary" disabled={loading} onClick={() => void load()}>
              <RefreshCw size={16} aria-hidden /> Refresh
            </button>
            <button className="btn btn-primary" disabled={exporting} onClick={() => void exportCsv()}>
              <Download size={16} aria-hidden /> Export CSV
            </button>
          </div>
        }
      />

      {error && <div className="banner danger mb-4" role="alert">{error}</div>}

      {loading ? (
        <Spinner label="Loading analytics…" />
      ) : !hasData ? (
        <EmptyState
          title="No analytics in this range"
          body="No appointments or consultations match the selected period and department. Adjust the filters or add records first."
        />
      ) : (
        <>
          <div className="grid cols-4 mb-4">
            <KpiCard label="No-show rate" value={noShow ? `${noShow.no_show_rate}%` : "—"} tone={noShow && noShow.no_show_rate > 15 ? "down" : "up"} />
            <KpiCard label="Completion rate" value={noShow ? `${noShow.completion_rate}%` : "—"} />
            <KpiCard label="Decided appointments" value={noShow?.total ?? 0} />
            <KpiCard label="Tracked window" value={`±${days} days`} />
          </div>

          <div className="grid cols-2 mb-4">
            <div className="card">
              <h3>Appointments per day</h3>
              {series.length === 0 ? (
                <EmptyState title="No daily data" body="No appointments fall in this period." />
              ) : (
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={series} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="count" stroke="#0d9488" strokeWidth={2} dot={false} name="Appointments" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="card">
              <h3>Department load</h3>
              {dept.length === 0 ? (
                <EmptyState title="No department data" body="No appointments in the selected department." />
              ) : (
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={dept} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="department" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#0d9488" radius={[4, 4, 0, 0]} name="Appointments" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          <div className="grid cols-2">
            <div className="card">
              <h3>Top diagnoses</h3>
              {diagnoses.length === 0 ? (
                <EmptyState title="No diagnoses yet" body="Diagnoses appear after doctors finalize consultations." />
              ) : (
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={diagnoses} dataKey="count" nameKey="name" outerRadius={90} label>
                        {diagnoses.map((_, i) => (
                          <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="card">
              <h3>How to read this</h3>
              <p className="small muted">
                The no-show rate is computed over decided appointments in the window (excluding pending).
                Department load counts both recent and already-booked appointments. Diagnoses come from completed
                consultations — the chart refreshes as doctors finalize visits.
              </p>
              <p className="small muted">
                Filters apply to all charts and to the authenticated CSV export. A doctor sees only their own
                appointments; an admin sees the whole hospital.
              </p>
            </div>
          </div>
        </>
      )}
    </>
  );
}
