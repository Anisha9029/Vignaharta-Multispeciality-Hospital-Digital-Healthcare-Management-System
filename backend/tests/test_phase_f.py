"""Phase F regression tests: reports, prescription PDFs and itemized billing."""
from __future__ import annotations

import os
import sys
from io import BytesIO

from sqlalchemy import select

sys.path.insert(0, os.path.dirname(__file__))

from app.core.ids import new_id  # noqa: E402
from app.db.models.clinical import Prescription, PrescriptionStatus  # noqa: E402
from app.db.models.pharmacy import BillItem, BillPayment, MedicineBatch  # noqa: E402
from app.db.models.users import PatientProfile, Role, User  # noqa: E402
from app.services import auth_service, report_service  # noqa: E402
from test_phase_d import api_env, get, headers, ok, post  # noqa: F401,E402


def _prescription_with_item(env, quantity: int = 4):
    db = env.db
    rx = Prescription(
        prescription_id=new_id(db, "prescription"),
        patient_id=env.ids["patient"],
        doctor_id=env.ids["doctor"],
        status=PrescriptionStatus.ISSUED,
    )
    db.add(rx)
    db.flush()
    from app.db.models.clinical import PrescriptionItem

    item = PrescriptionItem(
        prescription_id=rx.id,
        medicine_id=env.ids["medicine"],
        quantity=quantity,
        dosage="1 tablet",
        frequency="twice daily",
    )
    db.add(item)
    db.commit()
    return rx, item


def _other_patient(env):
    db = env.db
    user = User(
        public_id="VMH-F-P2",
        username="patient_f2",
        password_hash=auth_service.hash_password("Pass@0703"),
        full_name="Other Phase F Patient",
        role=Role.PATIENT,
        is_active=True,
    )
    db.add(user)
    db.flush()
    profile = PatientProfile(
        user_id=user.id, patient_id="VMH-PAT-F2", gender="Female"
    )
    db.add(profile)
    db.commit()
    token = auth_service.login(db, user.username, "Pass@0703")["access_token"]
    return profile, token


def _upload(env, filename: str, mime: str, payload: bytes = b"%PDF-1.4 test", role="doctor"):
    return env.client.post(
        "/api/v1/reports/patients/%s" % env.ids["patient"],
        headers=headers(env, role),
        data={
            "title": "Blood count",
            "report_type": "LAB",
            "description": "Uploaded from consultation",
        },
        files={"file": (filename, BytesIO(payload), mime)},
    )


def test_report_upload_validation_and_authenticated_download(api_env, monkeypatch, tmp_path):
    monkeypatch.setattr(report_service.settings, "storage_dir", str(tmp_path / "secure"))
    created = ok(_upload(api_env, "blood-count.PDF", "application/pdf"), 201)
    assert created["report_id"].startswith("LAB-")
    assert created["mime_type"] == "application/pdf"
    assert created["file_size"] == len(b"%PDF-1.4 test")
    assert "stored_path" not in created
    assert "/" not in created["original_filename"] and "\\" not in created["original_filename"]

    response = api_env.client.get(
        f"/api/v1/patients/me/reports/{created['report_id']}/download",
        headers=headers(api_env, "patient"),
    )
    assert response.status_code == 200
    assert response.content == b"%PDF-1.4 test"
    assert response.headers["content-type"].startswith("application/pdf")
    assert "attachment" in response.headers["content-disposition"]

    listed = ok(get(api_env, "/api/v1/patients/me/reports", "patient"))
    assert listed[0]["report_id"] == created["report_id"]
    assert listed[0]["download_url"].endswith("/download")

    _, other_token = _other_patient(api_env)
    denied = api_env.client.get(
        f"/api/v1/reports/{created['report_id']}/download",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 404

    invalid_ext = _upload(api_env, "malware.exe", "application/octet-stream")
    assert invalid_ext.status_code == 422
    mime_mismatch = _upload(api_env, "scan.pdf", "image/png")
    assert mime_mismatch.status_code == 422
    no_auth = api_env.client.post(
        f"/api/v1/reports/patients/{api_env.ids['patient']}",
        data={"title": "x"},
        files={"file": ("x.pdf", BytesIO(b"%PDF"), "application/pdf")},
    )
    assert no_auth.status_code == 401

    monkeypatch.setattr(report_service.settings, "max_upload_mb", 0)
    too_large = _upload(api_env, "big.pdf", "application/pdf")
    assert too_large.status_code == 413


def test_partial_dispensing_bills_only_dispensed_quantities(api_env):
    rx, item = _prescription_with_item(api_env, quantity=4)
    batch = api_env.db.execute(
        select(MedicineBatch).where(MedicineBatch.medicine_id == api_env.ids["medicine"])
    ).scalar_one()

    first = ok(post(api_env, "/api/v1/pharmacy/dispense", {
        "items": [{"prescription_item_id": item.id, "batch_id": batch.id, "quantity": 2}],
    }, "pharmacist"))
    assert first["status"] == "PARTIALLY_DISPENSED"
    bill = ok(get(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}", "pharmacist"))
    assert bill["amount"] == 20.0
    assert bill["status"] == "unpaid"
    assert bill["invoice_no"].startswith("INV-")
    assert len(bill["items"]) == 1
    assert bill["items"][0]["item_type"] == "MEDICINE"
    assert bill["items"][0]["quantity"] == 2

    second = ok(post(api_env, "/api/v1/pharmacy/dispense", {
        "items": [{"prescription_item_id": item.id, "batch_id": batch.id, "quantity": 2}],
    }, "pharmacist"))
    assert second["status"] == "DISPENSED"
    bill = ok(get(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}", "pharmacist"))
    assert bill["amount"] == 40.0
    assert len(bill["items"]) == 2

    api_env.db.expire_all()
    lines = api_env.db.execute(
        select(BillItem).where(BillItem.bill_id == bill["bill_id"])
    ).scalars().all()
    ids = [line.dispensing_record_id for line in lines]
    assert len(set(ids)) == 2
    assert all(item is not None for item in ids)


def test_payment_history_idempotency_and_invoice_pdf(api_env):
    rx, item = _prescription_with_item(api_env, quantity=2)
    batch = api_env.db.execute(
        select(MedicineBatch).where(MedicineBatch.medicine_id == api_env.ids["medicine"])
    ).scalar_one()
    ok(post(api_env, "/api/v1/pharmacy/dispense", {
        "items": [{"prescription_item_id": item.id, "batch_id": batch.id, "quantity": 2}],
    }, "pharmacist"))

    partial = ok(post(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}/pay", {
        "amount": "10.00", "method": "UPI", "idempotency_key": "pay-phasef-1",
    }, "pharmacist"))
    assert partial["status"] == "partially_paid"
    assert partial["paid_amount"] == 10.0
    assert len(partial["payments"]) == 1

    repeated = ok(post(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}/pay", {
        "amount": "10.00", "method": "UPI", "idempotency_key": "pay-phasef-1",
    }, "pharmacist"))
    assert len(repeated["payments"]) == 1
    assert repeated["paid_amount"] == 10.0

    final = ok(post(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}/pay", {
        "method": "CASH",
    }, "pharmacist"))
    assert final["status"] == "paid" and final["paid_amount"] == 20.0
    assert len(final["payments"]) == 2

    duplicate = post(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}/pay", {}, "pharmacist")
    assert duplicate.status_code == 409

    pdf = get(api_env, f"/api/v1/pharmacy/bills/{rx.prescription_id}/pdf", "pharmacist")
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-type"].startswith("application/pdf")

    patient_pdf = get(api_env, f"/api/v1/patients/me/bills/{rx.prescription_id}/pdf", "patient")
    assert patient_pdf.status_code == 200 and patient_pdf.content.startswith(b"%PDF")

    api_env.db.expire_all()
    payments = api_env.db.execute(select(BillPayment)).scalars().all()
    assert len(payments) == 2


def test_prescription_pdf_and_generated_document_list(api_env):
    rx, _ = _prescription_with_item(api_env, quantity=1)
    pdf = get(
        api_env,
        f"/api/v1/patients/{api_env.ids['patient']}/prescriptions/{rx.prescription_id}/pdf",
        "patient",
    )
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    other_profile, other_token = _other_patient(api_env)
    denied = api_env.client.get(
        f"/api/v1/patients/{other_profile.id}/prescriptions/{rx.prescription_id}/pdf",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 404

    documents = ok(get(api_env, "/api/v1/patients/me/documents", "patient"))
    assert any(doc["type"] == "PRESCRIPTION" and rx.prescription_id in doc["title"] for doc in documents)
    assert any(doc["type"] == "MEDICAL_SUMMARY" for doc in documents)
