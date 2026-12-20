from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, 
    ForeignKey, Text
)
from sqlalchemy.orm import relationship
from .database import Base

class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False, index=True)
    position = Column(String(100), nullable=False)  # Постовая медсестра, Процедурная, etc.
    department = Column(String(100), default="Терапевтическое отделение")
    rate = Column(Float, default=1.0)  # Ставка
    phone = Column(String(30), nullable=True)
    email = Column(String(100), nullable=True)
    med_checkup_date = Column(Date, nullable=True)     # Срок медосмотра
    accreditation_date = Column(Date, nullable=True)   # Срок аккредитации/сертификата
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)

    schedule_entries = relationship("ScheduleEntry", back_populates="staff", cascade="all, delete-orphan")


class ShiftType(Base):
    __tablename__ = "shift_types"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, nullable=False) # 'Д', 'Н', 'С', 'В', 'О', 'Б'
    name = Column(String(50), nullable=False)              # Дневная (12ч), Ночная (12ч), etc.
    hours = Column(Float, default=12.0)
    color_class = Column(String(30), default="primary")    # bootstrap badge class


class ScheduleEntry(Base):
    __tablename__ = "schedule_entries"

    id = Column(Integer, primary_key=True, index=True)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    shift_code = Column(String(10), nullable=False)
    hours = Column(Float, default=0.0)
    note = Column(String(200), nullable=True)
    is_confirmed = Column(Boolean, default=True)

    staff = relationship("Staff", back_populates="schedule_entries")


class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    category = Column(String(100), nullable=False) # Лекарственные средства, Антибиотики, ПКУ, ИМН
    form = Column(String(100), nullable=True)      # фл. 1.0г, амп. 2мл, упак., шт.
    unit = Column(String(20), default="шт.")       # шт., фл., амп., упак.
    is_pku = Column(Boolean, default=False)        # Предметно-количественный учет
    min_threshold = Column(Float, default=10.0)    # Неснижаемый остаток
    storage_conditions = Column(String(100), default="Комнатная (15-25°C)")

    batches = relationship("InventoryBatch", back_populates="medicine", cascade="all, delete-orphan")
    transactions = relationship("InventoryTransaction", back_populates="medicine", cascade="all, delete-orphan")


class InventoryBatch(Base):
    __tablename__ = "inventory_batches"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    batch_number = Column(String(50), nullable=False) # Серия/партия
    expiry_date = Column(Date, nullable=False, index=True) # Срок годности
    quantity = Column(Float, default=0.0)
    location = Column(String(100), default="Склад старшей медсестры") # Место хранения
    supplier_invoice = Column(String(100), nullable=True) # Накладная прихода
    receipt_date = Column(Date, default=date.today)

    medicine = relationship("Medicine", back_populates="batches")


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id = Column(Integer, primary_key=True, index=True)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("inventory_batches.id"), nullable=True)
    transaction_type = Column(String(30), nullable=False) # RECEIPT, DISPENSE, WRITE_OFF, TRANSFER
    quantity = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    from_location = Column(String(100), nullable=True)
    to_location = Column(String(100), nullable=True)
    document_ref = Column(String(100), nullable=True) # Номер требования, истории, акта
    performed_by = Column(String(100), default="Старшая медсестра")
    reason_or_notes = Column(Text, nullable=True)

    medicine = relationship("Medicine", back_populates="transactions")


class Ward(Base):
    __tablename__ = "wards"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String(50), nullable=False, unique=True)
    ward_type = Column(String(50), default="Стандартная") # Палата, ПИТ, Изолятор
    gender = Column(String(30), default="Любой") # Мужская, Женская, Любой
    bed_capacity = Column(Integer, default=4)
    notes = Column(String(200), nullable=True)

    patients = relationship("Patient", back_populates="ward")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False, index=True)
    history_number = Column(String(50), nullable=False, unique=True)
    admission_date = Column(Date, default=date.today)
    discharge_date = Column(Date, nullable=True)
    ward_id = Column(Integer, ForeignKey("wards.id"), nullable=True)
    bed_number = Column(Integer, default=1)
    diagnosis = Column(String(200), nullable=True)
    attending_doctor = Column(String(100), nullable=True)
    diet_table = Column(String(50), default="Стол № 15 (Общий)") # Стол 1, 5, 9, 10, 15
    status = Column(String(30), default="Лечится") # Лечится, Выписан

    ward = relationship("Ward", back_populates="patients")


class SanitationSchedule(Base):
    __tablename__ = "sanitation_schedules"

    id = Column(Integer, primary_key=True, index=True)
    room_name = Column(String(100), nullable=False)
    activity_type = Column(String(100), default="Генеральная уборка") # Ген. уборка, Кварцевание
    scheduled_date = Column(Date, nullable=False)
    completed_date = Column(Date, nullable=True)
    disinfectant = Column(String(150), default="Аламинол 3%")
    responsible_person = Column(String(100), nullable=True)
    status = Column(String(30), default="Запланировано") # Запланировано, Выполнено
    lamp_hours_added = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)
