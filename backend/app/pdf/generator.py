"""Server-side PDF generation with a consistent clinical theme.

Every report is built only from persisted rows. The theme is navy + teal on
white, with a header band, a confidentiality marker, a footer and page numbers.
No signature lines are fabricated: a report never implies a signature that the
database does not contain.
"""
import io
from datetime import date, datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from xml.sax.saxutils import escape

from app.core.config import settings
from app.db.models.clinical import (
    Consultation,
    Diagnosis,
    MedicalRecord,
    MedicalReport,
    NursingCareRecord,
    NursingNote,
    Prescription,
    Vitals,
)
from app.db.models.pharmacy import BillItem, BillPayment, PrescriptionBill
from app.db.models.users import PatientProfile

# --- Theme -----------------------------------------------------------------
NAVY = colors.HexColor("#0f2b46")
TEAL = colors.HexColor("#0d9488")
TEAL_LIGHT = colors.HexColor("#e6f4f1")
SLATE = colors.HexColor("#64748b")
GRID = colors.HexColor("#cbd5e1")
ZEBRA = colors.HexColor("#f8fafc")
DANGER = colors.HexColor("#b91c1c")

styles = getSampleStyleSheet()
TITLE = ParagraphStyle(
    "VMHTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=18, leading=22, textColor=NAVY, alignment=0, spaceAfter=6,
)
SUBTITLE = ParagraphStyle(
    "VMHSubtitle", parent=styles["Normal"], fontSize=9, leading=12, textColor=SLATE,
)
HEADING = ParagraphStyle(
    "VMHHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=11, leading=14, textColor=TEAL, spaceBefore=10, spaceAfter=4,
)
BODY = ParagraphStyle("VMHBody", parent=styles["Normal"], fontSize=8.5, leading=12)
SMALL = ParagraphStyle("VMHSmall", parent=styles["Normal"], fontSize=7.5, leading=10)
ITALIC = ParagraphStyle("VMHItalic", parent=styles["Italic"], fontSize=7.5, leading=10, textColor=SLATE)


def _safe(value, limit: int | None = None) -> str:
    text = "" if value is None else str(value)
    if limit is not None and len(text) > limit:
        text = text[: limit - 1] + "…"
    return escape(text)


def _page_frame(canvas, doc):
    """Header band, footer and page number, drawn on every page."""
    canvas.saveState()
    width, height = A4
    # Navy header band
    canvas.setFillColor(NAVY)
    canvas.rect(0, height - 2.0 * cm, width, 2.0 * cm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(2 * cm, height - 1.25 * cm, settings.app_name)
    canvas.setFillColor(colors.HexColor("#99f6e4"))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(2 * cm, height - 1.65 * cm, "Multispeciality Hospital · Clinical Document")
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawRightString(width - 2 * cm, height - 1.65 * cm, "CONFIDENTIAL")
    # Teal rule
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(2)
    canvas.line(0, height - 2.05 * cm, width, height - 2.05 * cm)
    # Footer
    canvas.setStrokeColor(GRID)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.3 * cm, width - 2 * cm, 1.3 * cm)
    canvas.setFillColor(SLATE)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(2 * cm, 0.9 * cm, f"{settings.app_name} · Confidential patient health information")
    canvas.drawRightString(
        width - 2 * cm, 0.9 * cm, f"Page {canvas.getPageNumber()}"
    )
    canvas.restoreState()


def _document(buf, title: str) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=2.6 * cm,
        bottomMargin=1.8 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        title=title,
        author=settings.app_name,
    )


def _table_style(header_bg=NAVY, zebra: bool = True, nrows: int | None = None) -> TableStyle:
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("LEADING", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if zebra and nrows:
        for row in range(1, nrows):
            if row % 2 == 0:
                commands.append(("BACKGROUND", (0, row), (-1, row), ZEBRA))
    return TableStyle(commands)


def _grid(rows, widths, header_bg=NAVY, zebra: bool = True) -> Table:
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(_table_style(header_bg, zebra, nrows=len(rows)))
    return table


def _empty(text: str) -> Paragraph:
    return Paragraph(f"<i>{escape(text)}</i>", SMALL)


def _patient_meta(db: Session, patient_id: int) -> tuple[PatientProfile | None, Paragraph]:
    profile = db.get(PatientProfile, patient_id)
    if profile is None:
        return None, Paragraph("Patient record not found.", BODY)
    meta = (
        f"<b>{_safe(profile.user.full_name if profile.user else 'Patient')}</b> · "
        f"ID {_safe(profile.patient_id)} · Blood {_safe(profile.blood_group or '-')} · "
        f"Allergies {_safe(profile.allergies or 'none')} · "
        f"Chronic {_safe(profile.chronic_conditions or 'none')}"
    )
    return profile, Paragraph(meta, BODY)


def _footer_note() -> Paragraph:
    return Paragraph(
        f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} by {settings.app_name}. "
        "This document summarises recorded data only and is not a substitute for clinical advice.",
        ITALIC,
    )


# --- Consultation ----------------------------------------------------------
def build_consultation_pdf(db: Session, consultation: Consultation) -> bytes:
    buf = io.BytesIO()
    doc = _document(buf, f"Consultation {consultation.id}")
    story = [Paragraph("Consultation Record", TITLE)]
    story.append(
        Paragraph(
            f"Encounter #{consultation.id} · Appointment {_safe(consultation.appointment_id)} · "
            f"Status {_safe(consultation.status.upper())} · "
            f"Recorded {consultation.created_at.strftime('%Y-%m-%d %H:%M') if consultation.created_at else '-'}",
            SUBTITLE,
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    _, meta = _patient_meta(db, consultation.patient_id)
    story.append(meta)
    doctor = consultation.doctor
    story.append(
        Paragraph(
            "Treating doctor: "
            + _safe(doctor.user.full_name if doctor and doctor.user else "-")
            + (f" · {_safe(doctor.specialization)}" if doctor and doctor.specialization else ""),
            BODY,
        )
    )
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("Clinical notes", HEADING))
    notes_rows = [
        ["Field", "Detail"],
        ["Symptoms", _safe(consultation.symptoms or consultation.chief_complaint or "-")],
        ["Symptom duration", _safe(consultation.symptom_duration or "-")],
        ["Observations", _safe(consultation.observations or "-")],
        ["Doctor notes", _safe(consultation.doctor_notes or "-")],
        ["Advice", _safe(consultation.advice or consultation.treatment_plan or "-")],
        ["Follow-up", consultation.follow_up_date.isoformat() if consultation.follow_up_date else "-"],
    ]
    story.append(_grid(notes_rows, [4 * cm, 12 * cm]))

    story.append(Paragraph("Diagnoses", HEADING))
    diagnoses = consultation.diagnoses or []
    if diagnoses:
        rows = [["#", "Diagnosis", "Notes"]] + [
            [str(i + 1), _safe(d.name), _safe(d.notes or "-")] for i, d in enumerate(diagnoses)
        ]
        story.append(_grid(rows, [1 * cm, 7 * cm, 8 * cm]))
    else:
        story.append(_empty("No diagnoses recorded."))

    story.append(Paragraph("Prescription", HEADING))
    if consultation.prescription_id:
        rx = db.execute(
            select(Prescription).where(Prescription.prescription_id == consultation.prescription_id)
        ).scalar_one_or_none()
        if rx is not None:
            rows = [["Medicine", "Dosage", "Frequency", "Days", "Qty", "Instructions"]]
            for item in rx.items:
                rows.append([
                    _safe(item.medicine.name if item.medicine else "-"),
                    _safe(item.dosage or "-"),
                    _safe(item.frequency or "-"),
                    str(item.duration_days or "-"),
                    str(item.quantity),
                    _safe(item.instructions or "-"),
                ])
            story.append(_grid(rows, [4.2 * cm, 2.6 * cm, 2.6 * cm, 1.4 * cm, 1.3 * cm, 3.9 * cm]))
        else:
            story.append(_empty("Prescription reference could not be resolved."))
    else:
        story.append(_empty("No prescription issued."))

    if consultation.amended_at:
        story.append(Paragraph("Amendment", HEADING))
        story.append(
            Paragraph(
                f"Amended {consultation.amended_at.strftime('%Y-%m-%d %H:%M')} · "
                f"Reason: {_safe(consultation.amendment_reason or '-')}",
                BODY,
            )
        )

    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


# --- Vitals ----------------------------------------------------------------
def build_vitals_pdf(
    db: Session,
    patient_id: int,
    from_date: date | None = None,
    to_date: date | None = None,
) -> bytes:
    buf = io.BytesIO()
    doc = _document(buf, "Vital signs monitoring")
    story = [Paragraph("Vital Signs Monitoring", TITLE)]
    range_text = f"{from_date.isoformat() if from_date else 'all time'} → {to_date.isoformat() if to_date else 'today'}"
    story.append(Paragraph(f"Reporting period: {range_text}", SUBTITLE))
    story.append(Spacer(1, 0.2 * cm))
    _, meta = _patient_meta(db, patient_id)
    story.append(meta)
    story.append(Spacer(1, 0.3 * cm))

    from datetime import time as _time
    from datetime import datetime as _dt

    query = select(Vitals).where(Vitals.patient_id == patient_id)
    if from_date:
        query = query.where(Vitals.recorded_at >= _dt.combine(from_date, _time.min))
    if to_date:
        query = query.where(Vitals.recorded_at <= _dt.combine(to_date, _time.max))
    rows = db.execute(query.order_by(Vitals.recorded_at.desc(), Vitals.id.desc())).scalars().all()

    abnormal = sum(1 for r in rows if r.is_abnormal)
    story.append(
        Paragraph(
            f"Readings: <b>{len(rows)}</b> · Abnormal: <b>{abnormal}</b>. "
            "Flags are descriptive review prompts, not diagnoses.",
            BODY,
        )
    )
    story.append(Spacer(1, 0.2 * cm))

    if rows:
        data = [["Recorded", "Nurse", "Temp °C", "BP", "HR", "SpO₂", "RR", "Sugar", "Flag"]]
        for v in rows:
            nurse = ""
            if v.recorder is not None:
                nurse = v.recorder.full_name
            data.append([
                v.recorded_at.strftime("%Y-%m-%d %H:%M") if v.recorded_at else "-",
                _safe(nurse or "-", 22),
                _safe(v.temperature_c if v.temperature_c is not None else "-"),
                f"{v.bp_systolic or '-'}/{v.bp_diastolic or '-'}",
                _safe(v.heart_rate if v.heart_rate is not None else "-"),
                _safe(v.spo2 if v.spo2 is not None else "-"),
                _safe(v.respiratory_rate if v.respiratory_rate is not None else "-"),
                _safe(v.blood_sugar if v.blood_sugar is not None else "-"),
                Paragraph(
                    f"<font color='#b91c1c'><b>Abnormal</b></font><br/>{_safe(v.abnormal_reasons or '', 60)}"
                    if v.is_abnormal else "Normal",
                    SMALL,
                ),
            ])
        story.append(_grid(data, [2.9 * cm, 3.0 * cm, 1.5 * cm, 1.8 * cm, 1.1 * cm, 1.2 * cm, 1.0 * cm, 1.4 * cm, 3.1 * cm]))

        story.append(Paragraph("Nursing notes on readings", HEADING))
        notes = [v for v in rows if v.observations or v.care_notes]
        if notes:
            for v in notes[:20]:
                story.append(
                    Paragraph(
                        f"<b>{v.recorded_at.strftime('%Y-%m-%d %H:%M') if v.recorded_at else '-'}</b> — "
                        f"{_safe(v.observations or '')} {_safe(v.care_notes or '')}",
                        SMALL,
                    )
                )
        else:
            story.append(_empty("No nursing notes attached to these readings."))
    else:
        story.append(_empty("No vitals recorded in this period."))

    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


# --- Nursing care ----------------------------------------------------------
def build_nursing_care_pdf(db: Session, patient_id: int) -> bytes:
    buf = io.BytesIO()
    doc = _document(buf, "Nursing care report")
    story = [Paragraph("Nursing Care Report", TITLE)]
    story.append(Paragraph("Nursing-authored care records and note history", SUBTITLE))
    story.append(Spacer(1, 0.2 * cm))
    _, meta = _patient_meta(db, patient_id)
    story.append(meta)
    story.append(Spacer(1, 0.3 * cm))

    records = db.execute(
        select(NursingCareRecord)
        .where(NursingCareRecord.patient_id == patient_id)
        .order_by(NursingCareRecord.created_at.desc())
    ).scalars().all()
    pending = sum(1 for r in records if r.status == "PENDING")
    completed = sum(1 for r in records if r.status == "COMPLETED")
    story.append(
        Paragraph(f"Care records: <b>{len(records)}</b> · PENDING <b>{pending}</b> · COMPLETED <b>{completed}</b>", BODY)
    )
    story.append(Spacer(1, 0.2 * cm))
    if records:
        data = [["Created", "Nurse", "Status", "Care details", "Completed"]]
        for r in records:
            data.append([
                r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "-",
                _safe(r.nurse.user.full_name if r.nurse and r.nurse.user else "-", 24),
                r.status,
                Paragraph(_safe(r.care_details, 160), SMALL),
                r.completed_at.strftime("%Y-%m-%d %H:%M") if r.completed_at else "-",
            ])
        story.append(_grid(data, [2.8 * cm, 3.4 * cm, 2.0 * cm, 6.4 * cm, 1.4 * cm]))
    else:
        story.append(_empty("No nursing care records."))

    story.append(Paragraph("Nursing notes", HEADING))
    notes = db.execute(
        select(NursingNote)
        .where(NursingNote.patient_id == patient_id)
        .order_by(NursingNote.created_at.desc())
    ).scalars().all()
    if notes:
        for n in notes[:40]:
            story.append(
                Paragraph(
                    f"<b>{n.created_at.strftime('%Y-%m-%d %H:%M') if n.created_at else '-'}</b> — "
                    f"{_safe(n.nurse.user.full_name if n.nurse and n.nurse.user else 'Nurse')}: "
                    f"{_safe(n.note)}",
                    SMALL,
                )
            )
    else:
        story.append(_empty("No nursing notes."))

    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


# --- Full medical history --------------------------------------------------
def build_medical_history_pdf(db: Session, patient_id: int) -> bytes:
    buf = io.BytesIO()
    doc = _document(buf, "Medical history")
    story = [Paragraph("Patient Medical History", TITLE)]
    story.append(Paragraph("Consultations, vitals, prescriptions, reports and nursing updates", SUBTITLE))
    story.append(Spacer(1, 0.2 * cm))
    _, meta = _patient_meta(db, patient_id)
    story.append(meta)
    story.append(Spacer(1, 0.25 * cm))

    consultations = db.execute(
        select(Consultation)
        .where(Consultation.patient_id == patient_id)
        .order_by(Consultation.created_at.desc())
    ).scalars().all()
    story.append(Paragraph(f"Consultations ({len(consultations)})", HEADING))
    if consultations:
        for c in consultations:
            doctor = c.doctor
            block = [
                Paragraph(
                    f"<b>{c.created_at.strftime('%Y-%m-%d %H:%M') if c.created_at else '-'}</b> · "
                    f"{_safe(c.status.upper())} · Dr. "
                    f"{_safe(doctor.user.full_name if doctor and doctor.user else '-')}",
                    BODY,
                ),
                Paragraph(
                    f"Symptoms: {_safe(c.symptoms or c.chief_complaint or '-')}"
                    + (f" (duration {_safe(c.symptom_duration)})" if c.symptom_duration else ""),
                    SMALL,
                ),
                Paragraph(
                    "Diagnosis: " + _safe(c.diagnosis or ", ".join(d.name for d in c.diagnoses) or "-"),
                    SMALL,
                ),
                Paragraph(f"Advice: {_safe(c.advice or c.treatment_plan or '-')}", SMALL),
                Spacer(1, 0.15 * cm),
            ]
            story.append(KeepTogether(block))
    else:
        story.append(_empty("No consultations recorded."))

    story.append(Paragraph("Diagnoses", HEADING))
    diagnoses = db.execute(
        select(Diagnosis).where(Diagnosis.patient_id == patient_id).order_by(Diagnosis.diagnosed_on.desc())
    ).scalars().all()
    if diagnoses:
        rows = [["Date", "Diagnosis", "Notes"]] + [
            [d.diagnosed_on.isoformat(), _safe(d.name), _safe(d.notes or "-", 90)] for d in diagnoses
        ]
        story.append(_grid(rows, [3 * cm, 6 * cm, 7 * cm]))
    else:
        story.append(_empty("No diagnoses recorded."))

    story.append(Paragraph("Vitals (latest 15)", HEADING))
    vitals = db.execute(
        select(Vitals).where(Vitals.patient_id == patient_id).order_by(Vitals.recorded_at.desc()).limit(15)
    ).scalars().all()
    if vitals:
        rows = [["When", "Temp", "BP", "HR", "SpO₂", "Flag"]] + [
            [
                v.recorded_at.strftime("%Y-%m-%d %H:%M") if v.recorded_at else "-",
                _safe(v.temperature_c if v.temperature_c is not None else "-"),
                f"{v.bp_systolic or '-'}/{v.bp_diastolic or '-'}",
                _safe(v.heart_rate if v.heart_rate is not None else "-"),
                _safe(v.spo2 if v.spo2 is not None else "-"),
                "Abnormal" if v.is_abnormal else "Normal",
            ]
            for v in vitals
        ]
        story.append(_grid(rows, [3.6 * cm, 2.2 * cm, 3.0 * cm, 2.0 * cm, 2.0 * cm, 3.2 * cm]))
    else:
        story.append(_empty("No vitals recorded."))

    story.append(Paragraph("Prescriptions", HEADING))
    rxs = db.execute(
        select(Prescription).where(Prescription.patient_id == patient_id).order_by(Prescription.created_at.desc())
    ).scalars().all()
    if rxs:
        for rx in rxs:
            story.append(
                Paragraph(
                    f"<b>{_safe(rx.prescription_id)}</b> · "
                    f"{rx.created_at.strftime('%Y-%m-%d') if rx.created_at else '-'} · "
                    f"{_safe(rx.status.value)}",
                    BODY,
                )
            )
            for item in rx.items:
                story.append(
                    Paragraph(
                        f"• {_safe(item.medicine.name if item.medicine else '-')}: "
                        f"{_safe(item.dosage or '')} {_safe(item.frequency or '')} "
                        f"× {item.duration_days or '?'} days, qty {item.quantity}"
                        + (f" · {_safe(item.instructions)}" if item.instructions else ""),
                        SMALL,
                    )
                )
    else:
        story.append(_empty("No prescriptions recorded."))

    story.append(Paragraph("Reports", HEADING))
    reports = db.execute(
        select(MedicalReport)
        .where(MedicalReport.patient_id == patient_id)
        .order_by(MedicalReport.report_date.desc())
    ).scalars().all()
    if reports:
        for r in reports:
            story.append(
                Paragraph(
                    f"• <b>{_safe(r.title)}</b> · {_safe(r.report_type or 'Report')} · "
                    f"{r.report_date.isoformat()}"
                    + (f" · {_safe(r.description)}" if r.description else ""),
                    SMALL,
                )
            )
    else:
        story.append(_empty("No uploaded reports."))

    story.append(Paragraph("Nursing updates", HEADING))
    notes = db.execute(
        select(NursingNote)
        .where(NursingNote.patient_id == patient_id)
        .order_by(NursingNote.created_at.desc())
    ).scalars().all()
    care = db.execute(
        select(NursingCareRecord)
        .where(NursingCareRecord.patient_id == patient_id)
        .order_by(NursingCareRecord.created_at.desc())
    ).scalars().all()
    if not notes and not care:
        story.append(_empty("No nursing updates."))
    for c in care:
        story.append(
            Paragraph(
                f"<b>{c.created_at.strftime('%Y-%m-%d %H:%M') if c.created_at else '-'}</b> · "
                f"{_safe(c.status)} · {_safe(c.care_details)}",
                SMALL,
            )
        )
    for n in notes:
        story.append(
            Paragraph(
                f"<b>{n.created_at.strftime('%Y-%m-%d %H:%M') if n.created_at else '-'}</b> · "
                f"{_safe(n.note)}",
                SMALL,
            )
        )

    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


# --- Legacy / retained builders -------------------------------------------
def build_records_pdf(db: Session, patient_id: int) -> bytes:
    """Backwards-compatible medical summary; now delegates to the history theme."""
    return build_medical_history_pdf(db, patient_id)


def _money_text(value) -> str:
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def build_prescription_pdf(db: Session, prescription: Prescription) -> bytes:
    """Prescription PDF built only from persisted prescription data."""
    buf = io.BytesIO()
    doc = _document(buf, f"Prescription {prescription.prescription_id}")
    story = [Paragraph("Prescription", TITLE)]
    patient = prescription.patient
    doctor = prescription.doctor
    story.append(
        Paragraph(
            f"<b>{_safe(prescription.prescription_id)}</b> · "
            f"{prescription.created_at.strftime('%Y-%m-%d %H:%M')} · "
            f"Status: {_safe(prescription.status.value)}",
            SUBTITLE,
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(
        Paragraph(
            "Patient: " + _safe(patient.user.full_name if patient and patient.user else "-")
            + f" · ID: {_safe(patient.patient_id if patient else '-')}",
            BODY,
        )
    )
    story.append(
        Paragraph(
            "Prescriber: "
            + _safe(f"Dr. {doctor.user.full_name}" if doctor and doctor.user else "-")
            + (f" · {_safe(doctor.specialization)}" if doctor and doctor.specialization else ""),
            BODY,
        )
    )
    story.append(Spacer(1, 0.4 * cm))

    rows = [["Medicine", "Dosage", "Frequency", "Days", "Qty", "Dispensed", "Instructions"]]
    for item in prescription.items:
        rows.append([
            _safe(item.medicine.name if item.medicine else "-"),
            _safe(item.dosage or "-"),
            _safe(item.frequency or "-"),
            str(item.duration_days or "-"),
            str(item.quantity),
            str(item.quantity_dispensed),
            _safe(item.instructions or "-"),
        ])
    story.append(_grid(rows, [3.8 * cm, 2.4 * cm, 2.4 * cm, 1.2 * cm, 1.2 * cm, 1.7 * cm, 3.3 * cm]))
    if prescription.notes:
        story.append(Spacer(1, 0.3 * cm))
        story.append(Paragraph(f"<b>Notes:</b> {_safe(prescription.notes)}", BODY))
    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


def build_bill_pdf(db: Session, bill: PrescriptionBill) -> bytes:
    """Invoice/receipt built from itemized lines and payment history."""
    detail_rows = db.execute(
        select(BillItem).where(BillItem.bill_id == bill.id).order_by(BillItem.id)
    ).scalars().all()
    payment_rows = db.execute(
        select(BillPayment).where(BillPayment.bill_id == bill.id).order_by(BillPayment.id)
    ).scalars().all()
    prescription = bill.prescription
    patient = prescription.patient if prescription else None
    total = sum((float(row.subtotal or 0) for row in detail_rows), 0.0)
    paid = sum((float(row.amount) for row in payment_rows), 0.0)

    buf = io.BytesIO()
    doc = _document(buf, f"Invoice {bill.invoice_no or bill.id}")
    story = [Paragraph("Tax Invoice / Receipt", TITLE)]
    story.append(
        Paragraph(
            f"Invoice: {_safe(bill.invoice_no or f'BILL-{bill.id}')} · "
            f"Status: {_safe(str(bill.status).upper())} · "
            f"Issued: {bill.created_at.strftime('%Y-%m-%d %H:%M') if bill.created_at else '-'}",
            SUBTITLE,
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            "Patient: " + _safe(patient.user.full_name if patient and patient.user else "-")
            + f" · Prescription: {_safe(prescription.prescription_id if prescription else '-')}",
            BODY,
        )
    )
    story.append(Spacer(1, 0.4 * cm))

    rows = [["Type", "Description", "Qty", "Unit price", "Subtotal"]]
    for row in detail_rows:
        rows.append([
            _safe(row.item_type),
            _safe(row.description),
            str(row.quantity),
            _money_text(row.unit_price),
            _money_text(row.subtotal),
        ])
    story.append(_grid(rows, [2.7 * cm, 7.5 * cm, 1.5 * cm, 2.2 * cm, 2.2 * cm]))
    story.append(Spacer(1, 0.3 * cm))

    totals = Table(
        [["Total", _money_text(total)], ["Paid", _money_text(paid)], ["Balance", _money_text(total - paid)]],
        colWidths=[4 * cm, 4 * cm],
    )
    totals.setStyle(_table_style(TEAL, zebra=False))
    story.append(totals)
    story.append(Spacer(1, 0.4 * cm))

    if payment_rows:
        story.append(Paragraph("Payments", HEADING))
        pay_rows = [["Paid at", "Method", "Amount", "Reference"]]
        for row in payment_rows:
            pay_rows.append([
                row.paid_at.strftime("%Y-%m-%d %H:%M") if row.paid_at else "-",
                _safe(row.method),
                _money_text(row.amount),
                _safe(row.reference or "-"),
            ])
        story.append(_grid(pay_rows, [4 * cm, 3 * cm, 3 * cm, 6 * cm]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(_footer_note())
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()


def _number(value, digits: int = 4) -> str:
    if value is None:
        return "—"
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def build_ml_analysis_pdf(
    metrics: dict, evaluation: dict, version: str | None = None
) -> bytes:
    """Professional model-analysis report built only from stored artifacts."""
    buf = io.BytesIO()
    doc = _document(buf, "Machine Learning Model Analysis")
    story = [Paragraph("Machine Learning Model Analysis", TITLE)]
    story.append(
        Paragraph(
            f"No-show risk · Random Forest · {_safe(version or 'production')} · "
            f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            SUBTITLE,
        )
    )
    story.append(Spacer(1, 0.35 * cm))

    holdout = evaluation.get("metrics", {})
    training = metrics or {}
    story.append(Paragraph("1. Scope and limitations", HEADING))
    story.append(
        Paragraph(
            "This model is a decision-support aid for appointment operations. It does not cancel, "
            "reject or prioritise patients automatically, and it must not be used for clinical "
            "diagnosis or urgent-care decisions. No patient identifiers or medical details appear "
            "in this report.",
            BODY,
        )
    )
    story.append(Spacer(1, 0.25 * cm))

    story.append(Paragraph("2. Model and dataset", HEADING))
    model_rows = [
        ["Item", "Value"],
        ["Model", "Random Forest classifier"],
        ["Registered version", _safe(version or "production")],
        ["Training rows (artifact)", str(training.get("n_rows", "—"))],
        ["Holdout rows (evaluation)", str(holdout.get("n_rows", "—"))],
        ["Positive rate (holdout)", _number(holdout.get("positive_rate"))],
        ["Trained at", str(training.get("trained_at") or "—")],
    ]
    story.append(_grid(model_rows, [5 * cm, 11 * cm]))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("3. Holdout performance", HEADING))
    perf_rows = [["Metric", "Value", "Interpretation"]]
    for key, label in (
        ("accuracy", "Accuracy"),
        ("precision", "Precision"),
        ("recall", "Recall"),
        ("f1", "F1 score"),
        ("roc_auc", "ROC AUC"),
        ("pr_auc", "PR AUC"),
    ):
        value = holdout.get(key)
        note = "Higher is better; compare with the majority-class baseline."
        if key == "recall" and value is not None:
            note = "Fraction of actual no-shows the model flags."
        perf_rows.append([label, _number(value), note])
    story.append(_grid(perf_rows, [3.5 * cm, 3 * cm, 9.5 * cm]))
    story.append(Spacer(1, 0.25 * cm))

    cm_data = evaluation.get("confusion_matrix", {})
    matrix = cm_data.get("matrix", [[], []])
    if len(matrix) == 2 and len(matrix[0]) == 2:
        story.append(
            Paragraph(
                f"Confusion matrix: TN {cm_data.get('true_negative', matrix[0][0])} · "
                f"FP {cm_data.get('false_positive', matrix[0][1])} · "
                f"FN {cm_data.get('false_negative', matrix[1][0])} · "
                f"TP {cm_data.get('true_positive', matrix[1][1])}",
                BODY,
            )
        )
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("4. Feature importance", HEADING))
    importance = evaluation.get("feature_importance", [])[:12]
    if importance:
        rows = [["Feature", "Importance"]] + [
            [_safe(item.get("feature", "—")), _number(item.get("importance"), 5)]
            for item in importance
        ]
        story.append(_grid(rows, [11 * cm, 5 * cm]))
    else:
        story.append(_empty("No feature importance data is available."))
    story.append(
        Paragraph(
            "These are global impurity-based importances from the fitted model. They are not "
            "case-specific explanations and do not imply causation.",
            ITALIC,
        )
    )
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("5. Baselines and fairness review", HEADING))
    baselines = evaluation.get("baselines", {})
    base_rows = [["Baseline", "Accuracy", "Precision", "Recall", "F1"]]
    for name, row in baselines.items():
        base_rows.append([
            _safe(name),
            _number(row.get("accuracy")),
            _number(row.get("precision")),
            _number(row.get("recall")),
            _number(row.get("f1")),
        ])
    story.append(_grid(base_rows, [4 * cm, 3 * cm, 3 * cm, 3 * cm, 3 * cm]))
    fairness = evaluation.get("fairness", {})
    flags = fairness.get("flags", [])
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            f"Fairness threshold: {_safe(fairness.get('threshold', '—'))}. "
            f"Flags raised: {len(flags)}. "
            + ("Review flagged differences before operational use." if flags else "No threshold flags recorded."),
            BODY,
        )
    )
    for flag in flags[:4]:
        story.append(
            Paragraph(
                f"• {_safe(flag.get('column', '—'))} / {_safe(flag.get('metric', '—'))}: "
                f"gap {_number(flag.get('gap'))} ({_safe(flag.get('worse_group', '—'))} vs "
                f"{_safe(flag.get('better_group', '—'))}).",
                SMALL,
            )
        )
    story.append(Spacer(1, 0.4 * cm))
    story.append(
        Paragraph(
            f"Report generated by {settings.app_name}. Source: stored model artifacts only; "
            "no patient records were read or included.",
            ITALIC,
        )
    )
    doc.build(story, onFirstPage=_page_frame, onLaterPages=_page_frame)
    return buf.getvalue()
