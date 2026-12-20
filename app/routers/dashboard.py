from datetime import date, timedelta
from collections import defaultdict
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import (
    Staff, ScheduleEntry, Medicine, InventoryBatch, 
    Ward, Patient, SanitationSchedule
)

router = APIRouter()

@router.get("/", response_class=HTMLResponse)
def get_dashboard(request: Request, db: Session = Depends(get_db)):
    from ..main import templates
    today = date.today()

    # 1. Patients & Beds
    wards = db.query(Ward).all()
    total_beds = sum(w.bed_capacity for w in wards) if wards else 0
    active_patients = db.query(Patient).filter(Patient.status == "Лечится").all()
    active_patients_count = len(active_patients)
    bed_occupancy_percent = round((active_patients_count / total_beds * 100), 1) if total_beds > 0 else 0

    # 2. Medicines & Batches Expiry
    sixty_days_ahead = today + timedelta(days=60)
    thirty_days_ahead = today + timedelta(days=30)
    
    expiring_batches = db.query(InventoryBatch)\
        .join(Medicine)\
        .filter(InventoryBatch.quantity > 0)\
        .filter(InventoryBatch.expiry_date <= sixty_days_ahead)\
        .order_by(InventoryBatch.expiry_date.asc())\
        .all()
    
    expiring_count = len(expiring_batches)
    critical_expiring_count = sum(1 for b in expiring_batches if b.expiry_date <= thirty_days_ahead)

    # 3. Low stock medicines
    all_medicines = db.query(Medicine).all()
    low_stock_count = 0
    for med in all_medicines:
        total_qty = sum(b.quantity for b in med.batches)
        if total_qty <= med.min_threshold:
            low_stock_count += 1

    # 4. Staff on duty today
    today_staff = db.query(ScheduleEntry)\
        .join(Staff)\
        .filter(ScheduleEntry.date == today)\
        .filter(ScheduleEntry.shift_code.in_(["Д", "Н", "С"]))\
        .all()

    # 5. Upcoming sanitation
    upcoming_sanitation = db.query(SanitationSchedule)\
        .order_by(SanitationSchedule.scheduled_date.asc())\
        .limit(5)\
        .all()

    # 6. Diet summary for active patients
    diet_summary = defaultdict(int)
    for p in active_patients:
        diet = p.diet_table or "Стол № 15 (Общий)"
        diet_summary[diet] += 1
    
    # Sort diet summary
    diet_summary = dict(sorted(diet_summary.items(), key=lambda item: item[1], reverse=True))

    # 7. Staff compliance alerts
    staff_alerts = []
    all_staff = db.query(Staff).filter(Staff.is_active == True).all()
    for s in all_staff:
        if s.med_checkup_date:
            days_to_checkup = (s.med_checkup_date - today).days
            if days_to_checkup <= 30:
                staff_alerts.append({
                    "staff": s,
                    "date": s.med_checkup_date,
                    "badge_color": "danger" if days_to_checkup <= 7 else "warning",
                    "message": f"Истекает срок медосмотра ({days_to_checkup} дн.)"
                })
        if s.accreditation_date:
            days_to_acc = (s.accreditation_date - today).days
            if days_to_acc <= 60:
                staff_alerts.append({
                    "staff": s,
                    "date": s.accreditation_date,
                    "badge_color": "danger" if days_to_acc <= 30 else "warning",
                    "message": f"Окончание срока аккредитации ({days_to_acc} дн.)"
                })

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_page": "dashboard",
            "today": today,
            "total_beds": total_beds,
            "active_patients_count": active_patients_count,
            "bed_occupancy_percent": bed_occupancy_percent,
            "expiring_batches": expiring_batches,
            "expiring_count": expiring_count,
            "critical_expiring_count": critical_expiring_count,
            "low_stock_count": low_stock_count,
            "today_staff": today_staff,
            "upcoming_sanitation": upcoming_sanitation,
            "diet_summary": diet_summary,
            "staff_alerts": staff_alerts,
        }
    )
