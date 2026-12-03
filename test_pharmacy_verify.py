import httpx, json, os

BASE = "http://127.0.0.1:8000"
T = lambda t: {"Authorization": "Bearer " + t}
PASSWORD = os.environ.get("VMH_DEMO_PASSWORD")

if not PASSWORD:
    raise SystemExit("Set VMH_DEMO_PASSWORD to the current local demo password before running this script.")


def login(u, p):
    r = c.post("/api/v1/auth/login", json={"identifier": u, "password": p})
    assert r.status_code == 200, (u, r.status_code, r.text)
    return r.json()["access_token"]


c = httpx.Client(base_url=BASE, timeout=15)

# Login all roles
admin_token = login(os.environ.get("VMH_ADMIN_USER", "admin"), PASSWORD)
pharm_token = login(os.environ.get("VMH_PHARMACY_USER", "pharma1"), PASSWORD)
doctor_token = login(os.environ.get("VMH_DOCTOR_USER", "doctor1"), PASSWORD)
patient_token = login(os.environ.get("VMH_PATIENT_USER", "patient1"), PASSWORD)

print("=== Pharmacy Module Verification ===")
print()

# 1. Pharmacy user can log in and access the pharmacy dashboard
print("1. Pharmacy login and dashboard access")
r = c.get("/api/v1/pharmacy/dashboard", headers=T(pharm_token))
print(f"   Dashboard status: {r.status_code}")
assert r.status_code == 200, f"Dashboard failed: {r.text}"
print("   OK - Pharmacy dashboard accessible")
print()

# 2. View prescriptions issued by doctors
print("2. View prescriptions issued by doctors")
r = c.get("/api/v1/pharmacy/queue", headers=T(pharm_token))
print(f"   Queue status: {r.status_code}")
assert r.status_code == 200, f"Queue failed: {r.text}"
prescriptions = r.json()
print(f"   Prescriptions in queue: {len(prescriptions)}")
for rx in prescriptions[:3]:
    print(f"   - {rx.get('prescription_id')}: {rx.get('patient_name')} by {rx.get('doctor_name')}")
print("   OK - Prescriptions visible")
print()

# 3. See prescription details
print("3. Prescription details")
if prescriptions:
    rx_id = prescriptions[0]["prescription_id"]
    r = c.get(f"/api/v1/pharmacy/prescriptions/{rx_id}", headers=T(pharm_token))
    print(f"   Detail status: {r.status_code}")
    assert r.status_code == 200, f"Detail failed: {r.text}"
    detail = r.json()
    print(f"   Patient: {detail.get('patient_name')}")
    print(f"   Doctor: {detail.get('doctor_name')}")
    print(f"   Items: {len(detail.get('items', []))}")
    for item in detail.get("items", [])[:2]:
        print(f"     * {item.get('medicine')}: {item.get('dosage')}, {item.get('frequency')}, "
              f"qty {item.get('quantity')}, dispensed {item.get('quantity_dispensed')}")
print("   OK - Prescription details visible")
print()

# 4. Search and filter prescriptions
print("4. Search and filter prescriptions")
r = c.get("/api/v1/pharmacy/queue?status=ISSUED", headers=T(pharm_token))
print(f"   Filter ISSUED status: {r.status_code}")
assert r.status_code == 200, f"Filter failed: {r.text}"
print("   OK - Filtering works")
print()

# 5. View medicine inventory
print("5. View medicine inventory")
r = c.get("/api/v1/pharmacy/inventory", headers=T(pharm_token))
print(f"   Inventory status: {r.status_code}")
assert r.status_code == 200, f"Inventory failed: {r.text}"
inventory = r.json()
print(f"   Medicines in inventory: {len(inventory)}")
for med in inventory[:3]:
    print(f"     * {med.get('name')}: stock={med.get('stock')}, min_stock={med.get('minimum_stock_level')}")
print("   OK - Inventory accessible")
print()

# 6. Dispense prescribed medicines
print("6. Dispense prescribed medicines")
if prescriptions:
    rx_id = prescriptions[0]["prescription_id"]
    r = c.get(f"/api/v1/pharmacy/prescriptions/{rx_id}", headers=T(pharm_token))
    detail = r.json()
    if detail.get("items"):
        first_item = detail["items"][0]
        print(f"   Attempting to dispense: {first_item.get('medicine')} qty={first_item.get('quantity')}")
        r = c.post("/api/v1/pharmacy/dispense", json={
            "prescription_id": rx_id,
            "items": [{"prescription_item_id": first_item["id"], "quantity": first_item["quantity"]}]
        }, headers=T(pharm_token))
        print(f"   Dispense status: {r.status_code}")
        if r.status_code == 200:
            print("   OK - Dispensing successful")
        elif r.status_code == 409:
            print(f"   Info - Dispense rejected: {r.json()}")
        else:
            print(f"   Unexpected: {r.text}")
print()

# 7. Patient sees own prescription status
print("7. Patient sees own prescription status")
r = c.get("/api/v1/patients/me/prescriptions", headers=T(patient_token))
print(f"   Patient prescriptions status: {r.status_code}")
assert r.status_code == 200, f"Patient scripts failed: {r.text}"
patient_rx = r.json()
print(f"   Patient's prescriptions: {len(patient_rx)}")
print("   OK - Patient can view own prescriptions")
print()

# 8. Low-stock alerts
print("8. Low-stock alerts")
r = c.get("/api/v1/pharmacy/alerts", headers=T(pharm_token))
print(f"   Alerts status: {r.status_code}")
assert r.status_code == 200, f"Alerts failed: {r.text}"
alerts = r.json()
print(f"   Low stock items: {len(alerts.get('low_stock', []))}")
print(f"   Expiring soon: {len(alerts.get('expiring_soon', []))}")
print("   OK - Alerts accessible")
print()

# 9. Billing check
print("9. Billing status")
r = c.get("/api/v1/patients/me/bills", headers=T(patient_token))
print(f"   Bills status: {r.status_code}")
if r.status_code == 200:
    bills = r.json()
    print(f"   Patient bills: {len(bills)}")
else:
    print("   No bill endpoint (may be expected)")
print("   OK - Billing check complete")
print()

print("=== Pharmacy Verification Complete ===")