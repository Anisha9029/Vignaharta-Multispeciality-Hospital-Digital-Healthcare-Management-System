"""Additive Phase B/C/F/H schema extensions.

This revision is deliberately idempotent: the live development database was
built partly by ``create_all`` and partly by earlier migrations, so some of
these objects already exist. Nothing is dropped, rewritten or deleted; missing
tables/columns are added and pre-existing labelled outcomes are marked as
already counted so the retraining counter begins at zero.

Revision ID: f7c2a9d41e30
Revises: d4e6f8a2b901
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = "f7c2a9d41e30"
down_revision = "d4e6f8a2b901"
branch_labels = None
depends_on = None


def _inspector():
    return sa.inspect(op.get_bind())


def _columns(table: str) -> set[str]:
    insp = _inspector()
    if table not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns(table)}


def _add_column(table: str, name: str, column: sa.Column) -> None:
    if name not in _columns(table):
        op.add_column(table, column)


def _create(table: str, *cols: sa.Column, **kwargs) -> None:
    if table not in _inspector().get_table_names():
        op.create_table(table, *cols, **kwargs)


def upgrade() -> None:
    # --- Repair drift from the earlier migrations -------------------------
    _add_column(
        "nurse_schedules", "break_start",
        sa.Column("break_start", sa.String(5), nullable=True),
    )
    _add_column(
        "nurse_schedules", "break_end",
        sa.Column("break_end", sa.String(5), nullable=True),
    )

    _create(
        "consultations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("appointment_id", sa.String(24), sa.ForeignKey("appointments.appointment_id"), unique=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), sa.ForeignKey("patients.id"), nullable=False, index=True),
        sa.Column("doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=False, index=True),
        sa.Column("chief_complaint", sa.Text(), nullable=True),
        sa.Column("symptoms", sa.Text(), nullable=True),
        sa.Column("observations", sa.Text(), nullable=True),
        sa.Column("diagnosis", sa.String(255), nullable=True),
        sa.Column("treatment_plan", sa.Text(), nullable=True),
        sa.Column("doctor_notes", sa.Text(), nullable=True),
        sa.Column("follow_up_date", sa.Date(), nullable=True),
        sa.Column("prescription_id", sa.String(24), sa.ForeignKey("prescriptions.prescription_id"), nullable=True, index=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    _create(
        "consultation_diagnoses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("consultation_id", sa.Integer(), sa.ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    _create(
        "prescription_bills",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("prescription_id", sa.Integer(), sa.ForeignKey("prescriptions.id"), nullable=False, unique=True, index=True),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("paid_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="unpaid"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("paid_at", sa.DateTime(), nullable=True),
        sa.Column("invoice_no", sa.String(32), nullable=True, unique=True, index=True),
        sa.Column("payment_method", sa.String(24), nullable=True),
    )

    # --- Leave lifecycle --------------------------------------------------
    _add_column(
        "doctor_leaves", "is_active",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    _add_column(
        "doctor_leaves", "created_at",
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    _add_column(
        "nurse_leaves", "is_active",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    _add_column(
        "nurse_leaves", "created_at",
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    # --- Doctor information card -----------------------------------------
    _add_column("doctors", "photo_url", sa.Column("photo_url", sa.String(255), nullable=True))

    # --- Secure report storage metadata ----------------------------------
    _add_column("medical_reports", "description", sa.Column("description", sa.Text(), nullable=True))
    _add_column("medical_reports", "original_filename", sa.Column("original_filename", sa.String(255), nullable=True))
    _add_column("medical_reports", "file_size", sa.Column("file_size", sa.Integer(), nullable=True))
    _add_column(
        "medical_reports", "doctor_id",
        sa.Column("doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=True, index=True),
    )
    _add_column(
        "medical_reports", "is_generated",
        sa.Column("is_generated", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    _add_column("medical_reports", "category", sa.Column("category", sa.String(60), nullable=True, index=True))

    # --- Itemized billing -------------------------------------------------
    _create(
        "bill_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("bill_id", sa.Integer(), sa.ForeignKey("prescription_bills.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("item_type", sa.String(24), nullable=False, index=True),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("unit_price", mysql.NUMERIC(12, 2), nullable=False, server_default="0"),
        sa.Column("subtotal", mysql.NUMERIC(12, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    _create(
        "bill_payments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("bill_id", sa.Integer(), sa.ForeignKey("prescription_bills.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("amount", mysql.NUMERIC(12, 2), nullable=False),
        sa.Column("method", sa.String(24), nullable=False, server_default="CASH"),
        sa.Column("reference", sa.String(80), nullable=True),
        sa.Column("idempotency_key", sa.String(80), nullable=True, unique=True, index=True),
        sa.Column("paid_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("paid_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    _add_column("prescription_bills", "invoice_no", sa.Column("invoice_no", sa.String(32), nullable=True, unique=True, index=True))
    _add_column("prescription_bills", "payment_method", sa.Column("payment_method", sa.String(24), nullable=True))

    # --- Scheduling holidays ---------------------------------------------
    _create(
        "holidays",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("holiday_date", sa.Date(), nullable=False, unique=True, index=True),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    # --- Conditional retraining bookkeeping ------------------------------
    _create(
        "model_training_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("version", sa.String(32), nullable=False, index=True),
        sa.Column("status", sa.String(20), nullable=False, index=True),
        sa.Column("reason", sa.String(40), nullable=False, server_default="manual"),
        sa.Column("labelled_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("error", sa.String(500), nullable=True),
        sa.Column("promoted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("triggered_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
    )
    _create(
        "ml_labelled_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("appointment_id", sa.Integer(), sa.ForeignKey("appointments.id"), nullable=False, unique=True, index=True),
        sa.Column("outcome", sa.String(16), nullable=False, index=True),
        sa.Column("source", sa.String(40), nullable=False, server_default="appointment_status"),
        sa.Column("counted", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
        sa.Column("training_run_id", sa.Integer(), nullable=True),
        sa.Column("labelled_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    # Historical outcomes are genuine labels but predate this counter: mark
    # them counted so only new outcomes can trigger retraining.
    op.execute(
        """
        INSERT INTO ml_labelled_records (appointment_id, outcome, source, counted, labelled_at)
        SELECT a.id,
               CASE WHEN a.status = 'NO_SHOW' THEN 'no_show' ELSE 'attended' END,
               'backfill', 1, COALESCE(a.completed_at, a.updated_at, NOW())
        FROM appointments a
        WHERE a.status IN ('NO_SHOW', 'COMPLETED')
          AND NOT EXISTS (
              SELECT 1 FROM ml_labelled_records l WHERE l.appointment_id = a.id
          )
        """
    )


def downgrade() -> None:
    """Intentionally data-preserving.

    This revision only adds nullable/defaulted schema. Some of the objects
    predate it on the live database and now hold clinical/billing history, so
    a physical downgrade could destroy records. The revision marker can be
    stepped back safely without touching data; use a verified backup for a
    physical rollback (see docs/OPERATIONS.md).
    """
    return
