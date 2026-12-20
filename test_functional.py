from starlette.testclient import TestClient
from datetime import date
from app.main import app
from app.database import SessionLocal
from app.models import Staff, Medicine, InventoryBatch, Patient, ScheduleEntry

def test_crud_flows():
    client = TestClient(app)
    db = SessionLocal()

    # 1. Test Adding a Medicine
    med_resp = client.post("/inventory/medicines/new", data={
        "name": "Амоксиклав 1000мг",
        "category": "Антибиотики",
        "form": "таб. п/о",
        "unit": "упак.",
        "min_threshold": 15.0,
        "storage_conditions": "Сухое место (до 25°C)",
        "is_pku": False
    }, follow_redirects=True)
    assert med_resp.status_code == 200
    med = db.query(Medicine).filter(Medicine.name == "Амоксиклав 1000мг").first()
    assert med is not None, "Medicine was not created"
    print("✓ Medicine creation OK")

    # 2. Test Receipt of Batch
    receipt_resp = client.post("/inventory/receipt", data={
        "medicine_id": med.id,
        "batch_number": "AMX-2026-01",
        "expiry_date": "2027-10-01",
        "quantity": 50.0,
        "location": "Склад старшей медсестры",
        "supplier_invoice": "ТН-TEST-99",
        "performed_by": "Смирнова Е.В."
    }, follow_redirects=True)
    assert receipt_resp.status_code == 200
    batch = db.query(InventoryBatch).filter(InventoryBatch.batch_number == "AMX-2026-01").first()
    assert batch is not None and batch.quantity == 50.0, "Batch was not created properly"
    print("✓ Inventory batch receipt OK")

    # 3. Test Dispense of Batch
    dispense_resp = client.post("/inventory/dispense", data={
        "batch_id": batch.id,
        "transaction_type": "DISPENSE",
        "quantity": 10.0,
        "document_ref": "Лист назначений",
        "to_location": "Пост №1",
        "reason_or_notes": "Выдача для пациентов"
    }, follow_redirects=True)
    assert dispense_resp.status_code == 200
    db.refresh(batch)
    assert batch.quantity == 40.0, f"Expected 40.0, got {batch.quantity}"
    print("✓ Inventory batch dispensing OK")

    # 4. Test Adding Staff Member
    staff_resp = client.post("/staff/new", data={
        "full_name": "Павлова Екатерина Сергеевна",
        "position": "Медицинская сестра палатная",
        "rate": 1.0,
        "phone": "+7 (999) 111-22-33",
        "email": "pavlova@hospital.ru",
        "med_checkup_date": "2027-05-10",
        "accreditation_date": "2028-01-15",
        "notes": "Новый сотрудник"
    }, follow_redirects=True)
    assert staff_resp.status_code == 200
    new_staff = db.query(Staff).filter(Staff.full_name == "Павлова Екатерина Сергеевна").first()
    assert new_staff is not None
    print("✓ Staff creation OK")

    # 5. Test Assigning Shift
    shift_resp = client.post("/schedule/set-shift", data={
        "staff_id": new_staff.id,
        "shift_date": "2026-10-29",
        "shift_code": "Д",
        "return_year": 2026,
        "return_month": 10
    }, follow_redirects=True)
    assert shift_resp.status_code == 200
    entry = db.query(ScheduleEntry).filter(
        ScheduleEntry.staff_id == new_staff.id,
        ScheduleEntry.shift_code == "Д"
    ).first()
    assert entry is not None and entry.hours == 12.0
    print("✓ Shift assignment OK")

    # 6. Test Patient Admission and Discharge
    admit_resp = client.post("/wards/admit", data={
        "full_name": "Тестовый Пациент Иванович",
        "history_number": "ИБ-TEST-01",
        "ward_id": 1,
        "bed_number": 3,
        "attending_doctor": "д-р Смирнов К.А.",
        "diet_table": "Стол № 9 (Диабетический)",
        "diagnosis": "Сахарный диабет"
    }, follow_redirects=True)
    assert admit_resp.status_code == 200
    pat = db.query(Patient).filter(Patient.history_number == "ИБ-TEST-01").first()
    assert pat is not None and pat.status == "Лечится"
    print("✓ Patient admission OK")

    discharge_resp = client.post("/wards/discharge", data={
        "patient_id": pat.id
    }, follow_redirects=True)
    assert discharge_resp.status_code == 200
    db.refresh(pat)
    assert pat.status == "Выписан"
    print("✓ Patient discharge OK")

    db.close()
    print("ALL FUNCTIONAL TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    test_crud_flows()
