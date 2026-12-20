import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import engine, Base
from .seed_data import init_db
from .routers import (
    dashboard, inventory, staff, schedule, wards, sanitation
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(
    title="HNurse - АРМ Старшей медицинской сестры",
    description="Комплексная автоматизация работы старшей медсестры отделения стационара",
    version="1.0.0"
)

# Static and Templates
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
static_dir = os.path.join(BASE_DIR, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include Routers
app.include_router(dashboard.router)
app.include_router(inventory.router)
app.include_router(staff.router)
app.include_router(schedule.router)
app.include_router(wards.router)
app.include_router(sanitation.router)

@app.on_event("startup")
def on_startup():
    # Initialize DB schema and seed data if fresh
    init_db()
