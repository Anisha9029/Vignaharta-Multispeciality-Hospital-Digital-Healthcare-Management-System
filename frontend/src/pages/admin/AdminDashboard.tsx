import { useEffect, useState } from "react";
import { Building2, CalendarDays, Cpu, Users } from "lucide-react";
import { get, post } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatCard, useToast } from "../../components/ui";

interface Kpi {
  total_patients: number;
  todays_appointments: number;
  month_appointments: number;
  pending_appointments: number;
}

interface Dept {
  id: number;
  name: string;
  description?: string;
  is_active: boolean;
  doctor_count: number;
}

interface MlStatus {
  has_model: boolean;
  active_version?: string;
  metrics?: { accuracy?: number; roc_auc?: number; f1?: number; n_rows?: number };
}

export function AdminDashboard() {
  const [kpi, setKpi] = useState<Kpi | null>(null);
  const [depts, setDepts] = useState<Dept[]>([]);
  const [ml, setMl] = useState<MlStatus | null>(null);
  const [training, setTraining] = useState(false);
  const [newDept, setNewDept] = useState("");
  const toast = useToast();

  const load = () => {
    get<Kpi>("/admin/kpi").then(setKpi).catch(() => toast("Could not load KPIs", "error"));
    get<Dept[]>("/admin/departments").then(setDepts).catch(() => undefined);
    get<MlStatus>("/ml/status").then(setMl).catch(() => setMl({ has_model: false }));
  };

  useEffect(() => {
    load();
  }, []);

  const train = async () => {
    if (ml?.has_model && !window.confirm("A trained model is already active. Retrain only if the artifact is invalid. Continue?")) {
      return;
    }
    setTraining(true);
    try {
      const out = await post<{ version: string; metrics: { accuracy: number; roc_auc: number } }>("/ml/train", {});
      toast(`Model ${out.version} trained — AUC ${out.metrics.roc_auc}`, "success");
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Training failed", "error");
    } finally {
      setTraining(false);
    }
  };

  const addDept = async () => {
    if (!newDept.trim()) return;
    try {
      await post("/admin/departments", { name: newDept.trim() });
      toast("Department created", "success");
      setNewDept("");
      get<Dept[]>("/admin/departments").then(setDepts);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Failed", "error");
    }
  };

  if (!kpi) return <Spinner label="Loading dashboard…" />;

  return (
    <div className="page-enter">
      <PageHeader title="Admin dashboard" sub="Hospital overview, departments and ML model" />

      <div className="grid cols-4 mb-4 stagger">
        <StatCard label="Registered patients" value={kpi.total_patients} icon={Users} />
        <StatCard label="Today's appointments" value={kpi.todays_appointments} icon={Building2} tone="info" />
        <StatCard label="This month" value={kpi.month_appointments} icon={CalendarDays} tone="info" />
        <StatCard
          label="Pending confirmation"
          value={kpi.pending_appointments}
          icon={Cpu}
          tone={kpi.pending_appointments > 0 ? "warn" : "ok"}
        />
      </div>

      <div className="grid cols-2">
        <div className="card">
          <div className="card-header">
            <h2 style={{ margin: 0 }}>Departments</h2>
            <div className="row">
              <input
                placeholder="New department…"
                value={newDept}
                onChange={(e) => setNewDept(e.target.value)}
                style={{ padding: "7px 10px", border: "1px solid var(--border)", borderRadius: 6 }}
              />
              <button className="btn btn-primary sm" onClick={addDept}>
                Add
              </button>
            </div>
          </div>
          {depts.length === 0 ? (
            <EmptyState title="No departments" />
          ) : (
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th>Department</th>
                    <th>Description</th>
                    <th>Doctors</th>
                  </tr>
                </thead>
                <tbody>
                  {depts.map((d) => (
                    <tr key={d.id}>
                      <td>{d.name}</td>
                      <td className="muted">{d.description}</td>
                      <td>{d.doctor_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h2>No-show risk model</h2>
          {!ml ? (
            <Spinner />
          ) : !ml.has_model ? (
            <>
              <p className="muted small">
                No model trained yet. Training generates a synthetic appointment history (threshold 2000 rows,
                seeded), trains a RandomForest, and registers the artifact.
              </p>
              <button className="btn btn-primary" onClick={train} disabled={training}>
                {training ? "Training…" : "Train model now"}
              </button>
            </>
          ) : (
            <>
              <div className="row mb-4">
                <span className="badge active">Active</span>
                <span className="muted small">{ml.active_version}</span>
              </div>
              <div className="grid cols-3 stagger">
                <StatCard label="Accuracy" value={ml.metrics?.accuracy ?? "—"} />
                <StatCard label="ROC AUC" value={ml.metrics?.roc_auc ?? "—"} />
                <StatCard label="F1" value={ml.metrics?.f1 ?? "—"} />
              </div>
              <p className="muted small mt-4">Trained on {ml.metrics?.n_rows} synthetic rows.</p>
              <button className="btn btn-secondary" onClick={train} disabled={training}>
                {training ? "Retraining…" : "Retrain"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
