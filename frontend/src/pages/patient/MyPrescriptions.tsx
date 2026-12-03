import { useEffect, useState } from "react";
import { FileDown, Pill } from "lucide-react";
import { download, get } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, StatusBadge, useToast } from "../../components/ui";

interface Rx {
  prescription_id: string;
  status: string;
  date: string;
  doctor?: string;
  items: {
    medicine: string;
    dosage?: string;
    frequency?: string;
    duration_days?: number;
    quantity: number;
    quantity_dispensed: number;
    instructions?: string;
  }[];
}

export function MyPrescriptions() {
  const [rxs, setRxs] = useState<Rx[] | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const toast = useToast();

  useEffect(() => {
    get<Rx[]>("/patients/me/prescriptions").then(setRxs).catch(() => toast("Failed to load prescriptions", "error"));
  }, []);

  const savePdf = async (rx: Rx) => {
    setBusy(rx.prescription_id);
    try {
      await download(
        `/patients/me/prescriptions/${rx.prescription_id}/pdf`,
        `prescription-${rx.prescription_id}.pdf`,
      );
      toast("Prescription downloaded", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "error");
    } finally {
      setBusy(null);
    }
  };

  if (!rxs) return <Spinner label="Loading prescriptions…" />;

  return (
    <div className="page-enter">
      <PageHeader title="My prescriptions" sub="Medicines prescribed by your doctors" />
      {rxs.length === 0 ? (
        <EmptyState title="No prescriptions yet" body="They appear here after a doctor prescribes medicine." />
      ) : (
        <div className="stagger">
          {rxs.map((rx) => (
            <div className="card mb-4" key={rx.prescription_id}>
              <div className="row between">
                <div className="row" style={{ gap: 10 }}>
                  <span className="logo-mark sm" aria-hidden>
                    <Pill size={16} />
                  </span>
                  <div>
                    <strong>{rx.prescription_id}</strong>
                    <div className="muted small">
                      {rx.date} · {rx.doctor}
                    </div>
                  </div>
                </div>
                <div className="row" style={{ gap: 8 }}>
                  <StatusBadge status={rx.status} />
                  <button
                    className="btn btn-secondary sm"
                    disabled={busy !== null}
                    onClick={() => void savePdf(rx)}
                  >
                    <FileDown size={14} aria-hidden /> {busy === rx.prescription_id ? "Preparing…" : "PDF"}
                  </button>
                </div>
              </div>
              <div className="table-wrap mt-4">
                <table className="data">
                  <thead>
                    <tr>
                      <th>Medicine</th>
                      <th>Dosage</th>
                      <th>Frequency</th>
                      <th>Duration</th>
                      <th>Qty</th>
                      <th>Dispensed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rx.items.map((it, i) => (
                      <tr key={i}>
                        <td>{it.medicine}</td>
                        <td>{it.dosage ?? "—"}</td>
                        <td>{it.frequency ?? "—"}</td>
                        <td>{it.duration_days ? `${it.duration_days} days` : "—"}</td>
                        <td>{it.quantity}</td>
                        <td>{it.quantity_dispensed}/{it.quantity}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
