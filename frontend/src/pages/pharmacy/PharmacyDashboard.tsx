import { useEffect, useState } from "react";
import { AlertTriangle, FileDown, Package, PackageCheck, Pill, Timer } from "lucide-react";
import { download, get, post } from "../../lib/api";
import { EmptyState, PageHeader, StatCard, Modal, Spinner, StatusBadge, useToast } from "../../components/ui";

interface QueueItem {
  prescription_id: string;
  patient_name?: string;
  doctor_name?: string;
  status: string;
  created_at: string;
  items: { id: number; medicine: string; quantity: number; quantity_dispensed: number; stock_available?: number | null }[];
}

interface Bill {
  bill_id: number;
  invoice_no: string;
  prescription_id: string;
  patient_name?: string | null;
  amount: number;
  paid_amount: number;
  balance: number;
  status: string;
  payment_method?: string | null;
  created_at: string;
  paid_at?: string | null;
  items: { id: number; item_type: string; description: string; quantity: number; unit_price: number; subtotal: number }[];
  payments: { id: number; amount: number; method: string; reference?: string | null; paid_at?: string | null }[];
}

interface Batch {
  medicine_id: number;
  medicine: string;
  batch_id: number;
  batch_no: string;
  expiry_date: string;
  quantity: number;
}

interface Detail {
  prescription_id: string;
  items: { id: number; medicine_id: number; medicine: string; quantity: number; quantity_dispensed: number }[];
  batches: Batch[];
}

interface Alerts {
  low_stock: { name: string; stock: number; minimum_stock_level: number }[];
  expiring_soon: { medicine: string; batch_no: string; expiry_date: string; quantity: number }[];
  expired: { medicine: string; batch_no: string; expiry_date: string; quantity: number }[];
}

export function PharmacyDashboard() {
  const [queue, setQueue] = useState<QueueItem[] | null>(null);
  const [bills, setBills] = useState<Bill[]>([]);
  const [alerts, setAlerts] = useState<Alerts | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [selected, setSelected] = useState<Record<number, { batch_id: number; quantity: number }[]>>({});
  const [bill, setBill] = useState<Bill | null>(null);
  const [billBusy, setBillBusy] = useState(false);
  const [payMethod, setPayMethod] = useState("CASH");
  const [payReference, setPayReference] = useState("");
  const [paymentKey, setPaymentKey] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const load = async () => {
    try {
      const [q, a, b] = await Promise.all([
        get<QueueItem[]>("/pharmacy/queue"),
        get<Alerts>("/pharmacy/alerts"),
        get<Bill[]>("/pharmacy/bills"),
      ]);
      setQueue(q);
      setAlerts(a);
      setBills(b);
    } catch {
      toast("Could not load pharmacy data", "error");
      setQueue([]);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openDetail = async (rxId: string) => {
    try {
      const d = await get<Detail>(`/pharmacy/prescriptions/${rxId}`);
      setDetail(d);
      // Fill allocations in FEFO order, splitting a line across batches when
      // the earliest-expiring batch alone cannot cover the remaining quantity.
      const preselect: Record<number, { batch_id: number; quantity: number }[]> = {};
      const today = new Date().toISOString().slice(0, 10);
      for (const item of d.items) {
        let remaining = item.quantity - item.quantity_dispensed;
        preselect[item.id] = [];
        const candidates = d.batches
          .filter((b) => b.medicine_id === item.medicine_id && b.expiry_date >= today)
          .sort((a, b) => a.expiry_date.localeCompare(b.expiry_date));
        for (const batch of candidates) {
          if (remaining <= 0) break;
          const take = Math.min(remaining, batch.quantity);
          if (take > 0) {
            preselect[item.id].push({ batch_id: batch.batch_id, quantity: take });
            remaining -= take;
          }
        }
      }
      setSelected(preselect);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Load failed", "error");
    }
  };

  const invoicePdf = async (prescriptionId: string) => {
    try {
      await download(`/pharmacy/bills/${prescriptionId}/pdf`, `invoice-${prescriptionId}.pdf`);
      toast("Invoice downloaded", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not download invoice", "error");
    }
  };

  const openBill = async (prescriptionId: string) => {
    try {
      setBill(await get<Bill>(`/pharmacy/bills/${prescriptionId}`));
      setPayMethod("CASH");
      setPayReference("");
      setPaymentKey(globalThis.crypto?.randomUUID?.() ?? `pay-${Date.now()}-${Math.random()}`);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load bill", "error");
    }
  };

  const payBill = async () => {
    if (!bill) return;
    setBillBusy(true);
    try {
      const paid = await post<Bill>(`/pharmacy/bills/${bill.prescription_id}/pay`, {
        method: payMethod,
        reference: payReference || null,
        idempotency_key: paymentKey,
      });
      setBill(paid);
      toast(`Payment recorded — ${paid.status} (₹${paid.paid_amount.toFixed(2)} paid)`, "success");
      void load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not record payment", "error");
    } finally {
      setBillBusy(false);
    }
  };

  const dispense = async () => {
    if (!detail) return;
    const items = Object.entries(selected).flatMap(([id, allocations]) =>
      allocations
        .filter((a) => a.batch_id && a.quantity > 0)
        .map((a) => ({ prescription_item_id: Number(id), batch_id: a.batch_id, quantity: a.quantity }))
    );
    if (items.length === 0) {
      toast("Nothing selected to dispense", "error");
      return;
    }
    setBusy(true);
    try {
      const out = await post<{ status: string }>("/pharmacy/dispense", { items });
      const prescriptionId = detail.prescription_id;
      toast(`Dispensed — prescription now ${out.status.replace("_", " ").toLowerCase()}`, "success");
      setDetail(null);
      void get<Bill>(`/pharmacy/bills/${prescriptionId}`)
        .then((data) => toast(`Bill ${data.bill_id}: ₹${data.amount} · ${data.status}`, "success"))
        .catch(() => undefined);
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Dispense failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (queue === null) return <Spinner label="Loading dispensing queue…" />;

  return (
    <div className="page-enter">
      <PageHeader title="Dispensing queue" sub="FEFO-based dispensing with live stock alerts" />

      <div className="grid cols-3 mb-4 stagger">
        <StatCard label="Awaiting dispensing" value={queue.length} icon={Pill} />
        <StatCard
          label="Low-stock medicines"
          value={alerts?.low_stock.length ?? 0}
          icon={AlertTriangle}
          tone={(alerts?.low_stock.length ?? 0) > 0 ? "warn" : "ok"}
        />
        <StatCard
          label="Expiring within 30 days"
          value={alerts?.expiring_soon.length ?? 0}
          icon={Timer}
          tone={(alerts?.expiring_soon.length ?? 0) > 0 ? "danger" : "info"}
        />
      </div>

      <div className="card mb-4">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>
            <Package size={17} style={{ verticalAlign: -3, marginRight: 7, color: "var(--teal-600)" }} aria-hidden />
            Queue
          </h2>
        </div>
        {queue.length === 0 ? (
          <EmptyState title="No pending prescriptions" body="New prescriptions from consultations appear here." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Prescription</th>
                  <th>Patient</th>
                  <th>Doctor</th>
                  <th>Items</th>
                  <th>Status</th>
                  <th>Bill</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {queue.map((q) => (
                  <tr key={q.prescription_id}>
                    <td className="nowrap">
                      {q.prescription_id}
                      <div className="muted small">{new Date(q.created_at).toLocaleDateString()}</div>
                    </td>
                    <td>{q.patient_name}</td>
                    <td>{q.doctor_name}</td>
                    <td>
                      {q.items.map((i) => (
                        <div key={i.id} className="small">
                          {i.medicine} × {i.quantity - i.quantity_dispensed}
                          {i.stock_available != null && (
                            <span className="muted small"> · stock {i.stock_available}</span>
                          )}
                        </div>
                      ))}
                    </td>
                    <td>
                      <StatusBadge status={q.status} />
                    </td>
                    <td>
                      <button className="btn btn-secondary sm" onClick={() => void openBill(q.prescription_id)}>
                        Bill
                      </button>
                    </td>
                    <td>
                      <button className="btn btn-primary sm" onClick={() => openDetail(q.prescription_id)}>
                        Dispense
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card mb-4">
        <div className="card-header">
          <h2 style={{ margin: 0 }}>
            <PackageCheck size={17} style={{ verticalAlign: -3, marginRight: 7, color: "var(--teal-600)" }} aria-hidden />
            Bills &amp; payments
          </h2>
        </div>
        {bills.length === 0 ? (
          <EmptyState title="No bills yet" body="Bills are created when a prescription is dispensed." />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Prescription</th>
                  <th>Patient</th>
                  <th>Amount</th>
                  <th>Paid / balance</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {bills.map((b) => (
                  <tr key={b.bill_id}>
                    <td className="nowrap">{b.invoice_no}</td>
                    <td className="nowrap">{b.prescription_id}</td>
                    <td>{b.patient_name ?? "—"}</td>
                    <td className="nowrap">₹{b.amount.toFixed(2)}</td>
                    <td className="nowrap">
                      ₹{b.paid_amount.toFixed(2)} / ₹{b.balance.toFixed(2)}
                    </td>
                    <td><StatusBadge status={b.status} /></td>
                    <td>
                      <div className="row" style={{ gap: 6 }}>
                        <button className="btn btn-secondary sm" onClick={() => void invoicePdf(b.prescription_id)}>
                          <FileDown size={14} aria-hidden /> PDF
                        </button>
                        <button className="btn btn-secondary sm" onClick={() => void openBill(b.prescription_id)}>
                          Open
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid cols-3">
        <div className="card">
          <h3>Low stock</h3>
          {(alerts?.low_stock ?? []).length === 0 ? (
            <p className="muted small">All good.</p>
          ) : (
            alerts!.low_stock.map((m) => (
              <div key={m.name} className="small mb-4 row between">
                <span>{m.name}</span>
                <span className="badge high">
                  {m.stock} / min {m.minimum_stock_level}
                </span>
              </div>
            ))
          )}
        </div>
        <div className="card">
          <h3>Expiring soon</h3>
          {(alerts?.expiring_soon ?? []).length === 0 ? (
            <p className="muted small">Nothing expiring in 30 days.</p>
          ) : (
            alerts!.expiring_soon.map((b, i) => (
              <div key={i} className="small mb-4 row between">
                <span>
                  {b.medicine} <span className="muted">({b.batch_no})</span>
                </span>
                <span className="badge pending">
                  {b.expiry_date} · {b.quantity}
                </span>
              </div>
            ))
          )}
        </div>
        <div className="card">
          <h3>Expired</h3>
          {(alerts?.expired ?? []).length === 0 ? (
            <p className="muted small">No expired batches.</p>
          ) : (
            alerts!.expired.map((b, i) => (
              <div key={i} className="small mb-4 row between">
                <span>{b.medicine}</span>
                <span className="badge expired">{b.expiry_date}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {detail && (
        <Modal title={`Dispense ${detail.prescription_id}`} onClose={() => setDetail(null)} wide>
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Medicine</th>
                  <th>Needed</th>
                  <th>Batch (FEFO order)</th>
                  <th>Expiry</th>
                  <th>Available</th>
                  <th>Qty</th>
                </tr>
              </thead>
              <tbody>
                {detail.items
                  .flatMap((item) => {
                    const allocations = selected[item.id] ?? [];
                    return (allocations.length ? allocations : [{ batch_id: 0, quantity: 0 }]).map((alloc, index) => ({
                      item,
                      alloc,
                      index,
                    }));
                  })
                  .map(({ item, alloc, index }) => {
                    const batches = detail.batches
                      .filter((b) => b.medicine_id === item.medicine_id)
                      .sort((a, b) => a.expiry_date.localeCompare(b.expiry_date));
                    const chosen = batches.find((b) => b.batch_id === alloc.batch_id);
                    const setAlloc = (patch: { batch_id?: number; quantity?: number }) =>
                      setSelected((s) => {
                        const current = [...(s[item.id] ?? [{ batch_id: 0, quantity: 0 }])];
                        current[index] = { ...current[index], ...patch };
                        return { ...s, [item.id]: current };
                      });
                    return (
                      <tr key={`${item.id}-${index}`}>
                        <td>{index === 0 ? item.medicine : `${item.medicine} (FEFO split)`}</td>
                        <td>{index === 0 ? item.quantity - item.quantity_dispensed : "—"}</td>
                        <td>
                          <select
                            value={alloc.batch_id || ""}
                            onChange={(e) => setAlloc({ batch_id: Number(e.target.value) })}
                          >
                            <option value="">Choose batch…</option>
                            {batches.map((b) => (
                              <option key={b.batch_id} value={b.batch_id}>
                                {b.batch_no}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="nowrap">{chosen?.expiry_date ?? "—"}</td>
                        <td>{chosen?.quantity ?? "—"}</td>
                        <td>
                          <input
                            type="number"
                            min={1}
                            max={item.quantity - item.quantity_dispensed}
                            style={{ width: 76, padding: 6, border: "1px solid var(--border)", borderRadius: 6 }}
                            value={alloc.quantity}
                            onChange={(e) => setAlloc({ quantity: Number(e.target.value) })}
                          />
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
            <p className="muted small mt-4">
              Quantities are pre-filled in FEFO order and can be split across batches to cover the full prescription.
            </p>
          </div>
          <div className="row mt-4" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-secondary" onClick={() => setDetail(null)}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={dispense} disabled={busy}>
              {busy ? "Dispensing…" : "Confirm dispense"}
            </button>
          </div>
        </Modal>
      )}

      {bill && (
        <Modal title={`Invoice ${bill.invoice_no}`} onClose={() => setBill(null)} wide>
          <div className="grid cols-3 mb-4">
            <div><span className="muted small">Total</span><div><strong>₹{bill.amount.toFixed(2)}</strong></div></div>
            <div><span className="muted small">Paid</span><div>₹{bill.paid_amount.toFixed(2)}</div></div>
            <div><span className="muted small">Balance</span><div>₹{bill.balance.toFixed(2)}</div></div>
          </div>
          <div className="row between small mb-4">
            <span className="muted">Status</span><StatusBadge status={bill.status} />
          </div>
          <div className="small muted mb-4">
            {bill.prescription_id} · {bill.patient_name ?? "—"}
            {bill.paid_at ? ` · Paid ${new Date(bill.paid_at).toLocaleString()}` : ""}
          </div>

          <div className="table-wrap mb-4">
            <table className="data">
              <thead>
                <tr><th>Type</th><th>Description</th><th>Qty</th><th>Rate</th><th>Amount</th></tr>
              </thead>
              <tbody>
                {bill.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.item_type}</td>
                    <td>{item.description}</td>
                    <td>{item.quantity}</td>
                    <td>₹{item.unit_price.toFixed(2)}</td>
                    <td>₹{item.subtotal.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mb-4">
            <strong className="small">Payment history</strong>
            {bill.payments.length === 0 ? (
              <p className="muted small">No payments recorded yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="data">
                  <thead><tr><th>When</th><th>Method</th><th>Amount</th><th>Reference</th></tr></thead>
                  <tbody>
                    {bill.payments.map((payment) => (
                      <tr key={payment.id}>
                        <td>{payment.paid_at ? new Date(payment.paid_at).toLocaleString() : "—"}</td>
                        <td>{payment.method}</td>
                        <td>₹{payment.amount.toFixed(2)}</td>
                        <td>{payment.reference ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {bill.balance > 0 && (
            <div className="row mb-4" style={{ gap: 10, alignItems: "flex-end" }}>
              <div style={{ flex: 1 }}>
                <label className="small muted">Method</label>
                <select value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                  {["CASH", "CARD", "UPI", "INSURANCE", "OTHER"].map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>
              <div style={{ flex: 2 }}>
                <label className="small muted">Reference (optional)</label>
                <input
                  value={payReference}
                  onChange={(e) => setPayReference(e.target.value)}
                  placeholder="Receipt / transaction ID"
                />
              </div>
            </div>
          )}

          <div className="row mt-4" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-secondary" onClick={() => void invoicePdf(bill.prescription_id)}>
              <FileDown size={14} aria-hidden /> PDF
            </button>
            <button className="btn btn-secondary" onClick={() => setBill(null)}>Close</button>
            {bill.balance > 0 && (
              <button className="btn btn-primary" disabled={billBusy} onClick={() => void payBill()}>
                {billBusy ? "Recording…" : `Pay ₹${bill.balance.toFixed(2)}`}
              </button>
            )}
          </div>
        </Modal>
      )}
    </div>
  );
}

