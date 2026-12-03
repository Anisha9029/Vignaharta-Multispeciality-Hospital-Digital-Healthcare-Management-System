"""Clinical workflow: consultation amendments, vitals audit, care records, alert dedupe.

Additive and data-preserving. No existing column is changed, renamed or dropped.

Revision ID: c7a1e9f2d4b8
Revises: b6e2d1a4c9f3
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa

revision = "c7a1e9f2d4b8"
down_revision = "b6e2d1a4c9f3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Consultation: duration, explicit advice, amendment audit ----------
    op.add_column("consultations", sa.Column("symptom_duration", sa.String(80), nullable=True))
    op.add_column("consultations", sa.Column("advice", sa.Text(), nullable=True))
    op.add_column("consultations", sa.Column("amended_at", sa.DateTime(), nullable=True))
    op.add_column("consultations", sa.Column("amendment_reason", sa.String(255), nullable=True))

    # --- Vitals: encounter link, edit snapshot, alert dedupe ---------------
    op.add_column("vitals", sa.Column("encounter_id", sa.Integer(), nullable=True))
    op.add_column("vitals", sa.Column("original_values", sa.Text(), nullable=True))
    op.add_column("vitals", sa.Column("edited_at", sa.DateTime(), nullable=True))
    op.add_column("vitals", sa.Column("edited_by", sa.Integer(), nullable=True))
    op.add_column("vitals", sa.Column("notified_at", sa.DateTime(), nullable=True))
    op.create_index("ix_vitals_encounter_id", "vitals", ["encounter_id"])
    op.create_index("ix_vitals_edited_by", "vitals", ["edited_by"])
    op.create_foreign_key(
        "fk_vitals_encounter_id", "vitals", "consultations", ["encounter_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_vitals_edited_by", "vitals", "users", ["edited_by"], ["id"]
    )

    # --- Medical reports can be attached to a consultation ------------------
    op.add_column("medical_reports", sa.Column("consultation_id", sa.Integer(), nullable=True))
    op.create_index("ix_medical_reports_consultation_id", "medical_reports", ["consultation_id"])
    op.create_foreign_key(
        "fk_medical_reports_consultation_id",
        "medical_reports",
        "consultations",
        ["consultation_id"],
        ["id"],
    )

    # --- Notification de-duplication ---------------------------------------
    op.add_column("notifications", sa.Column("dedupe_key", sa.String(120), nullable=True))
    op.create_index("ix_notifications_dedupe_key", "notifications", ["dedupe_key"])
    op.create_unique_constraint(
        "uq_notifications_user_dedupe", "notifications", ["user_id", "dedupe_key"]
    )

    # --- Nursing care records (PENDING / COMPLETED) -------------------------
    op.create_table(
        "nursing_care_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("patient_id", sa.Integer(), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("nurse_id", sa.Integer(), sa.ForeignKey("nurses.id"), nullable=False),
        sa.Column("doctor_id", sa.Integer(), sa.ForeignKey("doctors.id"), nullable=True),
        sa.Column(
            "assignment_id",
            sa.Integer(),
            sa.ForeignKey("patient_assignments.id"),
            nullable=True,
        ),
        sa.Column(
            "encounter_id", sa.Integer(), sa.ForeignKey("consultations.id"), nullable=True
        ),
        sa.Column("care_details", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="PENDING"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False
        ),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("completed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index(
        "ix_nursing_care_records_patient_id", "nursing_care_records", ["patient_id"]
    )
    op.create_index(
        "ix_nursing_care_records_nurse_id", "nursing_care_records", ["nurse_id"]
    )
    op.create_index(
        "ix_nursing_care_records_status", "nursing_care_records", ["status"]
    )


def downgrade() -> None:
    op.drop_table("nursing_care_records")

    op.drop_constraint("uq_notifications_user_dedupe", "notifications", type_="unique")
    op.drop_index("ix_notifications_dedupe_key", table_name="notifications")
    op.drop_column("notifications", "dedupe_key")

    op.drop_constraint("fk_medical_reports_consultation_id", "medical_reports", type_="foreignkey")
    op.drop_index("ix_medical_reports_consultation_id", table_name="medical_reports")
    op.drop_column("medical_reports", "consultation_id")

    op.drop_constraint("fk_vitals_edited_by", "vitals", type_="foreignkey")
    op.drop_constraint("fk_vitals_encounter_id", "vitals", type_="foreignkey")
    op.drop_index("ix_vitals_edited_by", table_name="vitals")
    op.drop_index("ix_vitals_encounter_id", table_name="vitals")
    op.drop_column("vitals", "notified_at")
    op.drop_column("vitals", "edited_by")
    op.drop_column("vitals", "edited_at")
    op.drop_column("vitals", "original_values")
    op.drop_column("vitals", "encounter_id")

    op.drop_column("consultations", "amendment_reason")
    op.drop_column("consultations", "amended_at")
    op.drop_column("consultations", "advice")
    op.drop_column("consultations", "symptom_duration")
