from datetime import date, datetime
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import SanitationSchedule, Staff

router = APIRouter(prefix="/sanitation", tags=["sanitation"])

@router.get("", response_class=HTMLResponse)
def get_sanitation(request: Request, db: Session = Depends(get_db)):
    from ..main import templates
    items = db.query(SanitationSchedule)\
        .order_by(SanitationSchedule.scheduled_date.desc())\
        .all()
    staff_list = db.query(Staff).filter(Staff.is_active == True).all()

    return templates.TemplateResponse(
        request=request,
        name="sanitation/index.html",
        context={
            "active_page": "sanitation",
            "items": items,
            "staff_list": staff_list
        }
    )

@router.post("/new")
def new_sanitation(
    room_name: str = Form(...),
    activity_type: str = Form(...),
    scheduled_date: str = Form(...),
    disinfectant: str = Form("Аламинол 3%"),
    lamp_hours_added: float = Form(0.0),
    responsible_person: str = Form(None),
    notes: str = Form(None),
    db: Session = Depends(get_db)
):
    sch_date = datetime.strptime(scheduled_date, "%Y-%m-%d").date()
    item = SanitationSchedule(
        room_name=room_name,
        activity_type=activity_type,
        scheduled_date=sch_date,
        disinfectant=disinfectant,
        lamp_hours_added=lamp_hours_added,
        responsible_person=responsible_person,
        notes=notes,
        status="Запланировано"
    )
    db.add(item)
    db.commit()

    return RedirectResponse(
        url="/sanitation?alert_msg=Мероприятие санэпидрежима успешно запланировано&alert_type=success", 
        status_code=303
    )

@router.post("/complete")
def complete_sanitation(
    item_id: int = Form(...),
    db: Session = Depends(get_db)
):
    item = db.query(SanitationSchedule).filter(SanitationSchedule.id == item_id).first()
    if item:
        item.status = "Выполнено"
        item.completed_date = date.today()
        db.commit()

    return RedirectResponse(
        url="/sanitation?alert_msg=Обработка отмечена как выполненная&alert_type=success", 
        status_code=303
    )
