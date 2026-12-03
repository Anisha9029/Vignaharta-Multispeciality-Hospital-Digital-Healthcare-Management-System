import { useEffect, useState } from "react";
import { get, post } from "../../lib/api";
import { EmptyState, PageHeader, Spinner, useToast } from "../../components/ui";

interface InvItem {
  id: number;
  name: string;
  generic_name?: string;
  category?: string;
  supplier?: string;
  stock: number;
  minimum_stock_level: number;
  selling_price: number;
}

export function InventoryPage() {
  const [rows, setRows] = useState<InvItem[] | null>(null);
  const [search, setSearch] = useState("");
  const [receiving, setReceiving] = useState<InvItem | null>(null);
  const [qty, setQty] = useState(50);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  const load = () =>
    get<InvItem[]>("/pharmacy/inventory")
      .then(setRows)
      .catch(() => toast("Could not load inventory", "error"));

  useEffect(() => {
    load();
  }, []);

  const receive = async () => {
    if (!receiving) return;
    setBusy(true);
    try {
      await post("/pharmacy/receive-stock", { medicine_id: receiving.id, quantity: qty });
      toast(`Received ${qty} × ${receiving.name}`, "success");
      setReceiving(null);
      load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (rows === null) return <Spinner label="Loading inventory…" />;

  const filtered = rows.filter(
    (r) => r.name.toLowerCase().includes(search.toLowerCase()) || (r.generic_name ?? "").toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <>
      <PageHeader
        title="Inventory"
        sub="Stock levels, batches and expiry tracking"
        actions={
          <input
            placeholder="Search medicine…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ padding: "9px 12px", border: "1px solid var(--border)", borderRadius: 6, width: 260 }}
          />
        }
      />

      <div className="card">
        {filtered.length === 0 ? (
          <EmptyState title="No medicines match" />
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th>Medicine</th>
                  <th>Generic</th>
                  <th>Category</th>
                  <th>Supplier</th>
                  <th>Stock</th>
                  <th>Min level</th>
                  <th>Price ₹</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {filtered.map((m) => (
                  <tr key={m.id}>
                    <td>{m.name}</td>
                    <td className="muted">{m.generic_name}</td>
                    <td>{m.category}</td>
                    <td>{m.supplier}</td>
                    <td>
                      {m.stock <= m.minimum_stock_level ? (
                        <span className="badge high">{m.stock} LOW</span>
                      ) : (
                        <span className="badge low">{m.stock}</span>
                      )}
                    </td>
                    <td>{m.minimum_stock_level}</td>
                    <td>{m.selling_price}</td>
                    <td>
                      <button
                        className="btn btn-secondary sm"
                        onClick={() => {
                          setReceiving(m);
                          setQty(50);
                        }}
                      >
                        Receive stock
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {receiving && (
        <div className="modal-backdrop" onClick={(e) => e.target === e.currentTarget && setReceiving(null)}>
          <div className="modal" style={{ maxWidth: 420 }}>
            <h2>Receive stock — {receiving.name}</h2>
            <div className="field">
              <label>Quantity</label>
              <input type="number" min={1} value={qty} onChange={(e) => setQty(Number(e.target.value))} />
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-secondary" onClick={() => setReceiving(null)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={receive} disabled={busy}>
                {busy ? "Saving…" : "Confirm receipt"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
