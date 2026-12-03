import { useEffect, useState } from "react";
import { FileDown, Receipt } from "lucide-react";
import { download, get } from "../../lib/api";
import { EmptyState, PageHeader, SectionTitle, Spinner, StatusBadge, useToast } from "../../components/ui";

interface Bill {
  bill_id: number;
  invoice_no: string;
  prescription_id: string;
  amount: number;
  paid_amount: number;
  balance: number;
  status: string;
  payment_method?: string | null;
  created_at?: string | null;
  paid_at?: string | null;
  items: { id: number; item_type: string; description: string; quantity: number; unit_price: number; subtotal: number }[];
  payments: { id: number; amount: number; method: string; reference?: string | null; paid_at?: string | null }[];
}

export function MyBills() {
  const [bills, setBills] = useState<Bill[] | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  useEffect(() => {
    get<Bill[]>("/patients/me/bills").then(setBills).catch(() => {
      toast("Could not load bills", "error");
      setBills([]);
    });
  }, []);

  const savePdf = async (bill: Bill) => {
    setBusy(true);
    try {
      await download(
        `/patients/me/bills/${bill.prescription_id}/pdf`,
        `${bill.invoice_no || `bill-${bill.bill_id}`}.pdf`,
      );
      toast("Invoice downloaded", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Download failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (!bills) return <Spinner label="Loading bills…" />;

  return (
    <div className="page-enter">
      <PageHeader title="My bills" sub="Itemized invoices and payment history from dispensed prescriptions" />
      {bills.length === 0 ? (
        <EmptyState title="No bills yet" body="A bill appears here when your prescription is dispensed." />
      ) : (
        <div className="stack">
          {bills.map((bill) => (
            <div className="card mb-4" key={bill.bill_id}>
              <div className="row between">
                <div className="row" style={{ gap: 10 }}>
                  <span className="logo-mark sm" aria-hidden><Receipt size={16} /></span>
                  <div>
                    <strong>{bill.invoice_no}</strong>
                    <div className="muted small">
                      {bill.prescription_id} · {bill.created_at ? new Date(bill.created_at).toLocaleString() : "—"}
                    </div>
                  </div>
                </div>
                <div className="row" style={{ gap: 8 }}>
                  <StatusBadge status={bill.status} />
                  <button className="btn btn-secondary sm" disabled={busy} onClick={() => void savePdf(bill)}>
                    <FileDown size={14} aria-hidden /> PDF
                  </button>
                  <button className="btn btn-secondary sm" onClick={() => setOpen(open === bill.bill_id ? null : bill.bill_id)}>
                    {open === bill.bill_id ? "Hide" : "Details"}
                  </button>
                </div>
              </div>

              <div className="grid cols-3 mt-4">
                <div><span className="muted small">Total</span><div><strong>₹{bill.amount.toFixed(2)}</strong></div></div>
                <div><span className="muted small">Paid</span><div>₹{bill.paid_amount.toFixed(2)}</div></div>
                <div><span className="muted small">Balance</span><div>₹{bill.balance.toFixed(2)}</div></div>
              </div>

              {open === bill.bill_id && (
                <div className="grid cols-2 mt-4">
                  <div>
                    <SectionTitle>Charge lines</SectionTitle>
                    <div className="table-wrap">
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
                  </div>
                  <div>
                    <SectionTitle>Payments</SectionTitle>
                    {bill.payments.length === 0 ? (
                      <EmptyState title="No payments recorded" />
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
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
