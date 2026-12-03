import { useCallback, useEffect, useState } from "react";
import { Download, FileText, RefreshCw, ShieldCheck } from "lucide-react";
import { download, get, post } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatCard, useToast } from "../../components/ui";

interface TrainingRun {
  version: string;
  status: string;
  reason: string;
  labelled_count: number;
  promoted: boolean;
  finished_at?: string | null;
  error?: string | null;
}

interface MlStatus {
  has_model: boolean;
  active_version?: string | null;
  metrics?: { accuracy?: number; roc_auc?: number; f1?: number; n_rows?: number };
  trained_at?: string | null;
  evaluation_available?: boolean;
  decision_support_only?: boolean;
  usage?: string;
  limitations?: string[];
  pending_labelled_records?: number;
  min_new_records?: number;
  retraining_ready?: boolean;
  last_training_run?: TrainingRun | null;
  model_card_available?: boolean;
  plots_available?: string[];
}

interface Evaluation {
  version: string;
  metrics: Record<string, number>;
  confusion_matrix: {
    true_negative: number;
    false_positive: number;
    false_negative: number;
    true_positive: number;
  };
  feature_importance: { feature: string; importance: number }[];
  baselines: Record<string, { accuracy?: number; precision?: number; recall?: number; f1?: number; error?: string }>;
  fairness: { threshold?: number; flags: { column: string; metric: string; gap: number; worse_group: string; better_group: string }[] };
  decision_support_only: boolean;
}

const pct = (value?: number) => (value === undefined ? "—" : `${(value * 100).toFixed(1)}%`);

export function MLAnalysisPage() {
  const [status, setStatus] = useState<MlStatus | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const reload = useCallback(async () => {
    try {
      setStatus(await get<MlStatus>("/ml/status"));
    } catch {
      toast("Could not load model status", "error");
    }
    try {
      setEvaluation(await get<Evaluation>("/ml/evaluation"));
    } catch {
      setEvaluation(null);
    }
  }, [toast]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const retrain = async (force: boolean) => {
    setBusy(true);
    try {
      await post(`/ml/train${force ? "?force=true" : ""}`);
      toast(force ? "Forced retraining completed" : "Model retrained", "success");
      await reload();
    } catch (error) {
      toast(error instanceof Error ? error.message : "Retraining failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const fetchFile = async (path: string, filename: string) => {
    setBusy(true);
    try {
      await download(path, filename);
      toast("Download started", "success");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Download failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (!status) return <Spinner label="Loading model analysis…" />;

  const version = status.active_version ?? evaluation?.version ?? "production";

  return (
    <div className="page-enter">
      <PageHeader
        title="Machine Learning Model Analysis"
        sub="Actual Random Forest evaluation from stored artifacts — admin only, no patient data"
        actions={
          <div className="row" style={{ gap: 8 }}>
            <button className="btn btn-secondary" disabled={busy} onClick={() => void reload()}>
              <RefreshCw size={16} aria-hidden /> Refresh
            </button>
            <button
              className="btn btn-primary"
              disabled={busy || !status.retraining_ready}
              title={
                status.retraining_ready
                  ? "Retrain with newly labelled outcomes"
                  : `Needs ${status.min_new_records ?? 20} newly labelled outcomes`
              }
              onClick={() => void retrain(false)}
            >
              Retrain model
            </button>
            <button
              className="btn btn-secondary"
              disabled={busy}
              title="Audited override: rebuild from synthetic data when real labels are insufficient"
              onClick={() => void retrain(true)}
            >
              Force retrain
            </button>
            <button
              className="btn btn-secondary"
              disabled={busy || !status.model_card_available}
              onClick={() => fetchFile("/ml/model-card", `vmh-model-card-${version}.md`)}
            >
              <FileText size={16} aria-hidden /> Model card
            </button>
            <button
              className="btn btn-primary"
              disabled={busy || !status.evaluation_available}
              onClick={() => fetchFile("/ml/report.pdf", `vmh-ml-analysis-${version}.pdf`)}
            >
              <FileText size={16} aria-hidden /> Download PDF
            </button>
            <button
              className="btn btn-secondary"
              disabled={busy || !status.evaluation_available}
              onClick={() => fetchFile("/ml/evaluation.csv", `vmh-ml-evaluation-${version}.csv`)}
            >
              <Download size={16} aria-hidden /> Evaluation CSV
            </button>
          </div>
        }
      />

      <div className="banner info mb-4" role="status">
        <ShieldCheck size={16} className="b-ico" aria-hidden />
        <span>
          Decision support only. This model never cancels or rejects appointments and is not used for
          clinical decisions. Scores must be reviewed by staff; synthetic provenance is recorded in the model card.
        </span>
      </div>

      <div className="card mb-4">
        <h2 style={{ marginTop: 0 }}>Controlled retraining</h2>
        <div className="grid cols-3" style={{ gap: 12 }}>
          <StatCard
            label="Pending verified labels"
            value={`${status.pending_labelled_records ?? 0} / ${status.min_new_records ?? 20}`}
            tone={status.retraining_ready ? "ok" : "info"}
          />
          <StatCard label="Retraining" value={status.retraining_ready ? "Ready" : "Waiting"} tone={status.retraining_ready ? "ok" : "warn"} />
          <StatCard label="Last run" value={status.last_training_run?.status ?? "—"} tone={status.last_training_run?.status === "succeeded" ? "ok" : "info"} />
        </div>
        <p className="small muted mt-3">
          {status.last_training_run
            ? `${status.last_training_run.version} · ${status.last_training_run.reason} · ${status.last_training_run.labelled_count} new label(s) · promoted: ${status.last_training_run.promoted ? "yes" : "no"}`
            : "No retraining run has been recorded yet."}
        </p>
        {(status.plots_available?.length ?? 0) > 0 && (
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            {status.plots_available?.map((plot) => (
              <button
                key={plot}
                className="btn btn-secondary"
                onClick={() => fetchFile(`/ml/plots/${encodeURIComponent(plot)}`, plot)}
              >
                {plot.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="card mb-4">
        <h2 style={{ marginTop: 0 }}>Actual usage and limitations</h2>
        <p className="small muted">{status.usage ?? "Advisory scoring only; no appointment status is changed automatically."}</p>
        <ul className="small muted" style={{ marginTop: 6 }}>
          {(status.limitations ?? [
            "Decision support only — never cancel or reject an appointment from this score.",
            "Trained on synthetic data, not verified hospital outcomes.",
          ]).map((item) => <li key={item}>{item}</li>)}
        </ul>
      </div>

      {!status.has_model ? (
        <EmptyState title="No trained model" body="Train a model from the admin dashboard before reviewing analysis." />
      ) : (
        <>
          <div className="grid cols-4 mb-4 stagger">
            <StatCard label="Accuracy" value={pct(evaluation?.metrics.accuracy ?? status.metrics?.accuracy)} />
            <StatCard label="ROC AUC" value={(evaluation?.metrics.roc_auc ?? status.metrics?.roc_auc ?? 0).toFixed(3)} tone="info" />
            <StatCard label="PR AUC" value={(evaluation?.metrics.pr_auc ?? 0).toFixed(3)} tone="info" />
            <StatCard label="Holdout rows" value={evaluation?.metrics.n_rows ?? status.metrics?.n_rows ?? "—"} />
          </div>

          <div className="card mb-4">
            <div className="card-header">
              <h2 style={{ margin: 0 }}>Artifact details</h2>
            </div>
            <div className="stack" style={{ gap: 6 }}>
              <div><b>Version:</b> {version}</div>
              <div><b>Trained at:</b> {status.trained_at ?? "—"}</div>
              <div><b>Training rows:</b> {status.metrics?.n_rows ?? "—"} · <b>Holdout rows:</b> {evaluation?.metrics.n_rows ?? "—"}</div>
              <div className="small muted">Feature scores below are global model importances, not case-specific explanations.</div>
            </div>
          </div>

          {evaluation ? (
            <div className="grid cols-2">
              <div className="card">
                <h2>Holdout metrics</h2>
                <div className="table-wrap">
                  <table className="data">
                    <tbody>
                      {Object.entries(evaluation.metrics).map(([key, value]) => (
                        <tr key={key}><td>{key.replace(/_/g, " ")}</td><td>{typeof value === "number" ? value.toFixed(4) : value}</td></tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <h2 className="mt-4">Confusion matrix</h2>
                <div className="table-wrap">
                  <table className="data">
                    <thead><tr><th /></tr></thead>
                    <tbody>
                      <tr>
                        <td>Actual no-show</td>
                        <td>FN {evaluation.confusion_matrix.false_negative}</td>
                        <td>TP {evaluation.confusion_matrix.true_positive}</td>
                      </tr>
                      <tr>
                        <td>Actual attendance</td>
                        <td>TN {evaluation.confusion_matrix.true_negative}</td>
                        <td>FP {evaluation.confusion_matrix.false_positive}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="card">
                <h2>Top feature importance</h2>
                <div className="table-wrap">
                  <table className="data">
                    <thead><tr><th>Feature</th><th>Importance</th></tr></thead>
                    <tbody>
                      {evaluation.feature_importance.slice(0, 12).map((item) => (
                        <tr key={item.feature}><td>{item.feature}</td><td>{item.importance.toFixed(5)}</td></tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState title="No evaluation artifact" body="The model is present but no evaluation.json was found." />
          )}

          {evaluation && (
            <div className="card mt-4">
              <h2>Baselines and fairness review</h2>
              <div className="table-wrap">
                <table className="data">
                  <thead><tr><th>Baseline</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
                  <tbody>
                    {Object.entries(evaluation.baselines).map(([name, row]) => (
                      <tr key={name}>
                        <td>{name}</td>
                        <td>{row.accuracy?.toFixed(4) ?? row.error ?? "—"}</td>
                        <td>{row.precision?.toFixed(4) ?? "—"}</td>
                        <td>{row.recall?.toFixed(4) ?? "—"}</td>
                        <td>{row.f1?.toFixed(4) ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="small muted mt-4">
                Fairness threshold {evaluation.fairness.threshold ?? "—"} · {evaluation.fairness.flags.length} flag(s)
              </p>
              {evaluation.fairness.flags.map((flag, index) => (
                <div key={index} className="small">
                  {flag.column} / {flag.metric}: gap {flag.gap.toFixed(4)} ({flag.worse_group} vs {flag.better_group})
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
