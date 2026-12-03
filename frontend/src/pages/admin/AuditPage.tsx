import { useEffect, useState } from "react";
import { get } from "../../lib/api";
import { PageHeader, Spinner, useToast } from "../../components/ui";

interface Log {
  id: number;
  user_id?: number;
  user_role?: string;
  action: string;
  entity?: string;
  entity_id?: string;
  ip_address?: string;
  outcome: string;
  detail?: string;
  created_at: string;
}

export function AuditPage() {
  const [logs, setLogs] = useState<Log[] | null>(null);
  const [page, setPage] = useState(1);
  const [action, setAction] = useState("");
  const [outcome, setOutcome] = useState("");
  const toast = useToast();

  const load = async (p = page) => {
    try {
      const qs = new URLSearchParams({ page: String(p) });
      if (action) qs.set("action", action);
      if (outcome) qs.set("outcome", outcome);
      const out = await get<{ total: number; logs: Log[] }>(`/admin/audit-logs?${qs.toString()}`);
      setLogs(out.logs);
    } catch {
      toast("Could not load audit logs", "error");
      setLogs([]);
    }
  };

  useEffect(() => {
    load(1);
    setPage(1);
  }, [outcome]);

  if (logs === null) return <Spinner label="Loading audit trail…" />;

  return (
    <>
      <PageHeader
        title="Audit logs"
        sub="Append-only trail of every sensitive action"
        actions={
          <div className="row">
            <input
              placeholder="Filter action…"
              value={action}
              onChange={(e) => setAction(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load(1)}
              style={{ padding: "8px 11px", border: "1px solid var(--border)", borderRadius: 6 }}
            />
            <select value={outcome} onChange={(e) => setOutcome(e.target.value)} style={{ padding: 8, border: "1px solid var(--border)", borderRadius: 6 }}>
              <option value="">All outcomes</option>
              <option value="SUCCESS">SUCCESS</option>
              <option value="FAILURE">FAILURE</option>
            </select>
            <button className="btn btn-secondary sm" onClick={() => load(1)}>
              Apply
            </button>
          </div>
        }
      />

      <div className="card">
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>When</th>
                <th>User</th>
                <th>Action</th>
                <th>Entity</th>
                <th>IP</th>
                <th>Outcome</th>
                <th>Detail</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="small nowrap">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="small">
                    {l.user_role ?? "—"} {l.user_id ? `#${l.user_id}` : ""}
                  </td>
                  <td className="small">{l.action}</td>
                  <td className="small muted">
                    {l.entity}
                    {l.entity_id ? ` ${l.entity_id}` : ""}
                  </td>
                  <td className="small muted">{l.ip_address}</td>
                  <td>{l.outcome === "SUCCESS" ? <span className="badge active">OK</span> : <span className="badge cancelled">FAIL</span>}</td>
                  <td className="small muted">{l.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="row mt-4" style={{ justifyContent: "center" }}>
          <button className="btn btn-secondary sm" disabled={page === 1} onClick={() => { setPage(page - 1); load(page - 1); }}>
            Previous
          </button>
          <span className="small muted">Page {page}</span>
          <button className="btn btn-secondary sm" disabled={logs.length < 50} onClick={() => { setPage(page + 1); load(page + 1); }}>
            Next
          </button>
        </div>
      </div>
    </>
  );
}
