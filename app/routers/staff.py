from datetime import date, datetime
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Staff

router = APIRouter(prefix="/staff", tags=["staff"])

@router.get("", response_class=HTMLResponse)
def get_staff_list(request: Request, db: Session = Depends(get_db)):
    from ..main import templates
    today = date.today()

    staff_list = db.query(Staff).order_by(Staff.is_active.desc(), Staff.id.asc()).all()

    alert_msg = request.query_params.get("alert_msg")
    alert_type = request.query_params.get("alert_type", "success")

    return templates.TemplateResponse(
        request=request,
        name="staff/index.html",
        context={
            "active_page": "staff",
            "today": today,
            "staff_list": staff_list,
            "alert_msg": alert_msg,
            "alert_type": alert_type
        }
    )

@router.post("/new")
def create_staff(
    full_name: str = Form(...),
    position: str = Form(...),
    rate: float = Form(1.0),
    phone: str = Form(None),
    email: str = Form(None),
    med_checkup_date: str = Form(None),
    accreditation_date: str = Form(None),
    notes: str = Form(None),
    db: Session = Depends(get_db)
):
    checkup = datetime.strptime(med_checkup_date, "%Y-%m-%d").date() if med_checkup_date else None
    acc = datetime.strptime(accreditation_date, "%Y-%m-%d").date() if accreditation_date else None

    staff = Staff(
        full_name=full_name,
        position=position,
        rate=rate,
        phone=phone,
        email=email,
        med_checkup_date=checkup,
        accreditation_date=acc,
        notes=notes,
        is_active=True
    )
    db.add(staff)
    db.commit()

    return RedirectResponse(
        url="/staff?alert_msg=Сотрудник успешно добавлен в штат отделения&alert_type=success", 
        status_code=303
    )

@router.post("/edit")
def edit_staff(
    staff_id: int = Form(...),
    full_name: str = Form(...),
    position: str = Form(...),
    rate: float = Form(1.0),
    phone: str = Form(None),
    email: str = Form(None),
    med_checkup_date: str = Form(None),
    accreditation_date: str = Form(None),
    notes: str = Form(None),
    db: Session = Depends(get_db)
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if staff:
        staff.full_name = full_name
        staff.position = position
        staff.rate = rate
        staff.phone = phone
        staff.email = email
        staff.med_checkup_date = datetime.strptime(med_checkup_date, "%Y-%m-%d").date() if med_checkup_date else None
        staff.accreditation_date = datetime.strptime(accreditation_date, "%Y-%m-%d").date() if accreditation_date else None
        staff.notes = notes
        db.commit()

    return RedirectResponse(
        url="/staff?alert_msg=Данные сотрудника успешно обновлены&alert_type=success", 
        status_code=303
    )
