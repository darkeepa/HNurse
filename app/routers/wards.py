from datetime import date
from collections import defaultdict
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Ward, Patient

router = APIRouter(prefix="/wards", tags=["wards"])

@router.get("", response_class=HTMLResponse)
def get_wards(request: Request, db: Session = Depends(get_db)):
    from ..main import templates
    wards = db.query(Ward).order_by(Ward.number.asc()).all()
    active_patients = db.query(Patient).filter(Patient.status == "Лечится").all()
    total_beds = sum(w.bed_capacity for w in wards)

    return templates.TemplateResponse(
        request=request,
        name="wards/index.html",
        context={
            "active_page": "wards",
            "wards": wards,
            "active_patients": active_patients,
            "total_beds": total_beds
        }
    )

@router.post("/admit")
def admit_patient(
    full_name: str = Form(...),
    history_number: str = Form(...),
    ward_id: int = Form(...),
    bed_number: int = Form(1),
    attending_doctor: str = Form(None),
    diet_table: str = Form("Стол № 15 (Общий)"),
    diagnosis: str = Form(None),
    db: Session = Depends(get_db)
):
    patient = Patient(
        full_name=full_name,
        history_number=history_number,
        ward_id=ward_id,
        bed_number=bed_number,
        attending_doctor=attending_doctor,
        diet_table=diet_table,
        diagnosis=diagnosis,
        admission_date=date.today(),
        status="Лечится"
    )
    db.add(patient)
    db.commit()

    return RedirectResponse(
        url="/wards?alert_msg=Пациент успешно госпитализирован в отделение&alert_type=success", 
        status_code=303
    )

@router.post("/discharge")
def discharge_patient(
    patient_id: int = Form(...),
    db: Session = Depends(get_db)
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if patient:
        patient.status = "Выписан"
        patient.discharge_date = date.today()
        patient.ward_id = None
        db.commit()

    return RedirectResponse(
        url="/wards?alert_msg=Пациент выписан, койка освобождена&alert_type=success", 
        status_code=303
    )

@router.get("/diet-report", response_class=HTMLResponse)
def get_diet_report(request: Request, db: Session = Depends(get_db)):
    from ..main import templates
    today = date.today()

    patients = db.query(Patient)\
        .filter(Patient.status == "Лечится")\
        .order_by(Patient.ward_id.asc(), Patient.bed_number.asc())\
        .all()

    diet_summary = defaultdict(int)
    for p in patients:
        diet = p.diet_table or "Стол № 15 (Общий)"
        diet_summary[diet] += 1

    return templates.TemplateResponse(
        request=request,
        name="wards/diet_report.html",
        context={
            "today": today,
            "patients": patients,
            "diet_summary": dict(diet_summary)
        }
    )
