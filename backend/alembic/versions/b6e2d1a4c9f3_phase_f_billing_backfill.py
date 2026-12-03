"""Phase F: link bill lines to dispensing events and backfill legacy bills.

Additive and data-preserving. Existing aggregate bills gain one LEGACY line for
their recorded amount and one payment row when money was already recorded, so
the new itemized views never invent or double-count revenue.

Revision ID: b6e2d1a4c9f3
Revises: f7c2a9d41e30
Create Date: 2026-11-30
"""
from datetime import datetime

from alembic import op
import sqlalchemy as sa

revision = "b6e2d1a4c9f3"
down_revision = "f7c2a9d41e30"
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    if table not in sa.inspect(op.get_bind()).get_table_names():
        return set()
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    if "bill_items" in sa.inspect(op.get_bind()).get_table_names():
        if "dispensing_record_id" not in _columns("bill_items"):
            op.add_column(
                "bill_items",
                sa.Column(
                    "dispensing_record_id",
                    sa.Integer(),
                    sa.ForeignKey("dispensing_records.id"),
                    nullable=True,
                ),
            )
        indexes = {
            idx["name"]
            for idx in sa.inspect(op.get_bind()).get_indexes("bill_items")
        }
        if "ix_bill_items_dispensing_record_id" not in indexes:
            op.create_index(
                "ix_bill_items_dispensing_record_id",
                "bill_items",
                ["dispensing_record_id"],
            )

    bind = op.get_bind()
    if "prescription_bills" not in sa.inspect(bind).get_table_names():
        return
    if "bill_items" not in sa.inspect(bind).get_table_names():
        return

    bills = bind.execute(
        sa.text(
            "SELECT id, amount, paid_amount, status, payment_method, paid_at, "
            "created_at, invoice_no FROM prescription_bills ORDER BY id"
        )
    ).mappings().all()

    for bill in bills:
        bill_id = int(bill["id"])
        has_items = bind.execute(
            sa.text("SELECT 1 FROM bill_items WHERE bill_id = :bill_id LIMIT 1"),
            {"bill_id": bill_id},
        ).first()
        if has_items is None:
            amount = float(bill["amount"] or 0)
            bind.execute(
                sa.text(
                    "INSERT INTO bill_items "
                    "(bill_id, item_type, description, quantity, unit_price, subtotal, "
                    "dispensing_record_id, created_at) "
                    "VALUES (:bill_id, 'LEGACY', :description, 1, :amount, :amount, NULL, :created_at)"
                ),
                {
                    "bill_id": bill_id,
                    "description": "Legacy prescription charge (recorded before itemization)",
                    "amount": amount,
                    "created_at": bill["created_at"] or datetime.now(),
                },
            )

        has_payment = bind.execute(
            sa.text("SELECT 1 FROM bill_payments WHERE bill_id = :bill_id LIMIT 1"),
            {"bill_id": bill_id},
        ).first()
        paid = float(bill["paid_amount"] or 0)
        if has_payment is None and paid > 0:
            bind.execute(
                sa.text(
                    "INSERT INTO bill_payments "
                    "(bill_id, amount, method, reference, idempotency_key, paid_by_user_id, paid_at) "
                    "VALUES (:bill_id, :amount, :method, :reference, NULL, NULL, :paid_at)"
                ),
                {
                    "bill_id": bill_id,
                    "amount": paid,
                    "method": (bill["payment_method"] or "CASH")[:24],
                    "reference": "legacy payment",
                    "paid_at": bill["paid_at"] or bill["created_at"] or datetime.now(),
                },
            )

        if not bill["invoice_no"]:
            created = bill["created_at"] or datetime.now()
            stamp = created.strftime("%Y%m%d") if hasattr(created, "strftime") else datetime.now().strftime("%Y%m%d")
            bind.execute(
                sa.text(
                    "UPDATE prescription_bills SET invoice_no = :invoice_no WHERE id = :bill_id"
                ),
                {"bill_id": bill_id, "invoice_no": f"INV-{stamp}-{bill_id:06d}"},
            )


def downgrade() -> None:
    """Data-preserving: imported rows may now be referenced by real payments."""
    return
