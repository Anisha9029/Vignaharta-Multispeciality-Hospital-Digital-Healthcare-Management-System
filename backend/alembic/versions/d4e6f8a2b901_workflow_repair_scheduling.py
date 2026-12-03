"""Workflow repair: configurable shifts, nurse schedules, queue and vitals links.

Revision ID: d4e6f8a2b901
Revises: a2b91440d911
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa

revision = "d4e6f8a2b901"
down_revision = "a2b91440d911"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- demo account marker -------------------------------------------------
    op.add_column("users", sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()))

    # --- configurable doctor schedules --------------------------------------
    op.add_column("doctor_schedules", sa.Column("shift", sa.String(16), nullable=True))
    op.add_column("doctor_schedules", sa.Column("break_start", sa.String(5), nullable=True))
    op.add_column("doctor_schedules", sa.Column("break_end", sa.String(5), nullable=True))
    op.add_column("doctor_schedules", sa.Column("max_per_slot", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("doctor_schedules", sa.Column("valid_from", sa.Date(), nullable=True))
    op.add_column("doctor_schedules", sa.Column("valid_until", sa.Date(), nullable=True))

    # Capacity per slot is configurable. The single-slot UNIQUE key prevented
    # max_per_slot > 1; application-level locking now protects the same invariant.
    op.drop_constraint("uq_doctor_slot", "appointments", type_="unique")
    op.create_index("ix_appointments_doctor_slot", "appointments", ["doctor_id", "slot_start"])

    # --- nurse schedules and leave ------------------------------------------
    op.create_table(
        "nurse_schedules",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nurse_id", sa.Integer(), sa.ForeignKey("nurses.id"), nullable=False, index=True),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("shift", sa.String(16), nullable=False),
        sa.Column("start_time", sa.String(5), nullable=False),
        sa.Column("end_time", sa.String(5), nullable=False),
        sa.Column("ward", sa.String(64), nullable=True),
        sa.Column("max_patients", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "nurse_leaves",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nurse_id", sa.Integer(), sa.ForeignKey("nurses.id"), nullable=False, index=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.String(255), nullable=True),
    )

    # --- pharmacy queue ------------------------------------------------------
    op.create_table(
        "pharmacy_queue",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("prescription_id", sa.Integer(), sa.ForeignKey("prescriptions.id"), nullable=False, unique=True, index=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="PENDING"),
        sa.Column("patient_id", sa.Integer(), sa.ForeignKey("patients.id"), nullable=False, index=True),
        sa.Column("doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )

    # --- vitals linked to assignment and responsible doctor ------------------
    op.add_column("vitals", sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("patient_assignments.id"), nullable=True, index=True))
    op.add_column("vitals", sa.Column("doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=True, index=True))
    op.add_column("vitals", sa.Column("observations", sa.Text(), nullable=True))
    op.add_column("vitals", sa.Column("care_notes", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("vitals", "care_notes")
    op.drop_column("vitals", "observations")
    op.drop_column("vitals", "doctor_id")
    op.drop_column("vitals", "assignment_id")
    op.drop_table("pharmacy_queue")
    op.drop_table("nurse_leaves")
    op.drop_table("nurse_schedules")
    op.drop_index("ix_appointments_doctor_slot", table_name="appointments")
    op.create_unique_constraint("uq_doctor_slot", "appointments", ["doctor_id", "slot_start"])
    op.drop_column("doctor_schedules", "valid_until")
    op.drop_column("doctor_schedules", "valid_from")
    op.drop_column("doctor_schedules", "max_per_slot")
    op.drop_column("doctor_schedules", "break_end")
    op.drop_column("doctor_schedules", "break_start")
    op.drop_column("doctor_schedules", "shift")
    op.drop_column("users", "is_demo")
