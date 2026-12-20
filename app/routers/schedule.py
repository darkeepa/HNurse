import calendar
from datetime import date, datetime
from fastapi import APIRouter, Depends, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Staff, ScheduleEntry, ShiftType

router = APIRouter(prefix="/schedule", tags=["schedule"])

RUSSIAN_MONTHS = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]

RUSSIAN_WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

@router.get("", response_class=HTMLResponse)
def get_schedule(
    request: Request,
    year: int = Query(None),
    month: int = Query(None),
    db: Session = Depends(get_db)
):
    from ..main import templates
    today = date.today()
    cur_year = year or today.year
    cur_month = month or today.month

    # Calculate month bounds
    _, days_in_month = calendar.monthrange(cur_year, cur_month)

    # Days list: (day_number, weekday_short, is_weekend)
    month_days = []
    for d in range(1, days_in_month + 1):
        dt = date(cur_year, cur_month, d)
        wd = dt.weekday()
        month_days.append((d, RUSSIAN_WEEKDAYS[wd], wd in (5, 6)))

    all_staff = db.query(Staff).filter(Staff.is_active == True).order_by(Staff.id.asc()).all()

    # Fetch existing entries for month
    start_date = date(cur_year, cur_month, 1)
    end_date = date(cur_year, cur_month, days_in_month)

    entries = db.query(ScheduleEntry)\
        .filter(ScheduleEntry.date >= start_date, ScheduleEntry.date <= end_date)\
        .all()

    # Group entries by staff_id -> {day: entry}
    staff_entries_map = {}
    for e in entries:
        if e.staff_id not in staff_entries_map:
            staff_entries_map[e.staff_id] = {}
        staff_entries_map[e.staff_id][e.date.day] = e

    # Build schedule rows
    standard_norm = 168.0  # Base working hours standard for month
    schedule_rows = []
    for s in all_staff:
        days_map = staff_entries_map.get(s.id, {})
        total_hours = sum(entry.hours for entry in days_map.values())
        norm_hours = round(standard_norm * (s.rate or 1.0), 1)

        schedule_rows.append({
            "staff": s,
            "days_map": days_map,
            "total_hours": total_hours,
            "norm_hours": norm_hours
        })

    # Prev / Next month calculations
    if cur_month == 1:
        prev_month = 12
        prev_year = cur_year - 1
    else:
        prev_month = cur_month - 1
        prev_year = cur_year

    if cur_month == 12:
        next_month = 1
        next_year = cur_year + 1
    else:
        next_month = cur_month + 1
        next_year = cur_year

    return templates.TemplateResponse(
        request=request,
        name="schedule/index.html",
        context={
            "active_page": "schedule",
            "year": cur_year,
            "month": cur_month,
            "month_name": RUSSIAN_MONTHS[cur_month],
            "month_days": month_days,
            "schedule_rows": schedule_rows,
            "all_staff": all_staff,
            "prev_year": prev_year,
            "prev_month": prev_month,
            "next_year": next_year,
            "next_month": next_month
        }
    )

@router.post("/set-shift")
def set_shift(
    staff_id: int = Form(...),
    shift_date: str = Form(...),
    shift_code: str = Form(...),
    return_year: int = Form(...),
    return_month: int = Form(...),
    db: Session = Depends(get_db)
):
    dt = datetime.strptime(shift_date, "%Y-%m-%d").date()

    # Determine hours
    hours_map = {
        "Д": 12.0,
        "Н": 12.0,
        "С": 24.0,
        "В": 0.0,
        "О": 0.0,
        "Б": 0.0
    }
    hours = hours_map.get(shift_code, 0.0)

    entry = db.query(ScheduleEntry).filter(
        ScheduleEntry.staff_id == staff_id,
        ScheduleEntry.date == dt
    ).first()

    if entry:
        entry.shift_code = shift_code
        entry.hours = hours
    else:
        entry = ScheduleEntry(
            staff_id=staff_id,
            date=dt,
            shift_code=shift_code,
            hours=hours,
            is_confirmed=True
        )
        db.add(entry)

    db.commit()

    return RedirectResponse(
        url=f"/schedule?year={return_year}&month={return_month}", 
        status_code=303
    )

@router.post("/autofill")
def autofill_schedule(
    staff_id: int = Form(...),
    year: int = Form(...),
    month: int = Form(...),
    pattern: str = Form(...),
    offset: int = Form(0),
    db: Session = Depends(get_db)
):
    _, days_in_month = calendar.monthrange(year, month)

    # Patterns
    patterns_map = {
        "D_N_V_V": ["Д", "Н", "В", "В"],
        "S_V_V_V": ["С", "В", "В", "В"],
        "D_D_V_V": ["Д", "Д", "В", "В"]
    }
    hours_map = {"Д": 12.0, "Н": 12.0, "С": 24.0, "В": 0.0, "О": 0.0, "Б": 0.0}

    # Remove existing entries for this month
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)
    db.query(ScheduleEntry).filter(
        ScheduleEntry.staff_id == staff_id,
        ScheduleEntry.date >= start_date,
        ScheduleEntry.date <= end_date
    ).delete()

    for d in range(1, days_in_month + 1):
        dt = date(year, month, d)
        if pattern == "D_ONLY_WEEKDAYS":
            if dt.weekday() < 5:
                code = "Д"
                hours = 8.0
            else:
                code = "В"
                hours = 0.0
        else:
            cycle = patterns_map.get(pattern, ["Д", "Н", "В", "В"])
            code = cycle[(d - 1 + offset) % len(cycle)]
            hours = hours_map.get(code, 0.0)

        entry = ScheduleEntry(
            staff_id=staff_id,
            date=dt,
            shift_code=code,
            hours=hours,
            is_confirmed=True
        )
        db.add(entry)

    db.commit()

    return RedirectResponse(
        url=f"/schedule?year={year}&month={month}", 
        status_code=303
    )

@router.get("/print-t13", response_class=HTMLResponse)
def print_t13(
    request: Request,
    year: int = Query(...),
    month: int = Query(...),
    db: Session = Depends(get_db)
):
    from ..main import templates
    _, days_in_month = calendar.monthrange(year, month)

    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    all_staff = db.query(Staff).filter(Staff.is_active == True).order_by(Staff.id.asc()).all()
    entries = db.query(ScheduleEntry)\
        .filter(ScheduleEntry.date >= start_date, ScheduleEntry.date <= end_date)\
        .all()

    staff_entries_map = {}
    for e in entries:
        if e.staff_id not in staff_entries_map:
            staff_entries_map[e.staff_id] = {}
        staff_entries_map[e.staff_id][e.date.day] = e

    rows = []
    for s in all_staff:
        days_map = staff_entries_map.get(s.id, {})
        total_hours = sum(entry.hours for entry in days_map.values())
        days_worked = sum(1 for entry in days_map.values() if entry.hours > 0)

        rows.append({
            "staff": s,
            "days_map": days_map,
            "total_hours": total_hours,
            "days_worked": days_worked
        })

    return templates.TemplateResponse(
        request=request,
        name="schedule/print_t13.html",
        context={
            "year": year,
            "month": month,
            "month_name": RUSSIAN_MONTHS[month],
            "days_in_month": days_in_month,
            "rows": rows
        }
    )
