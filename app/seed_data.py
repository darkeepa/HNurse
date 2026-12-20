from datetime import date, timedelta
from .database import SessionLocal, engine
from .models import (
    Base, Staff, ShiftType, ScheduleEntry, 
    Medicine, InventoryBatch, InventoryTransaction,
    Ward, Patient, SanitationSchedule
)

def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Check if already seeded
    if db.query(ShiftType).count() > 0:
        db.close()
        return

    print("Seeding initial medical database...")
    today = date.today()

    # 1. Shift Types
    shift_types = [
        ShiftType(code="Д", name="Дневная смена (12ч)", hours=12.0, color_class="primary"),
        ShiftType(code="Н", name="Ночная смена (12ч)", hours=12.0, color_class="dark"),
        ShiftType(code="С", name="Суточная смена (24ч)", hours=24.0, color_class="info"),
        ShiftType(code="В", name="Выходной день", hours=0.0, color_class="secondary"),
        ShiftType(code="О", name="Очередной отпуск", hours=0.0, color_class="warning"),
        ShiftType(code="Б", name="Больничный лист", hours=0.0, color_class="danger"),
    ]
    db.add_all(shift_types)
    db.commit()

    # 2. Staff Members
    staff_members = [
        Staff(
            full_name="Смирнова Елена Викторовна",
            position="Старшая медицинская сестра",
            rate=1.0,
            phone="+7 (916) 123-45-01",
            email="smirnova.ev@hospital.ru",
            med_checkup_date=today + timedelta(days=120),
            accreditation_date=today + timedelta(days=365),
            notes="Высшая квалификационная категория. Ответственная за ПКУ и санэпидрежим."
        ),
        Staff(
            full_name="Иванова Ольга Сергеевна",
            position="Медицинская сестра палатная",
            rate=1.25,
            phone="+7 (916) 234-56-02",
            email="ivanova.os@hospital.ru",
            med_checkup_date=today + timedelta(days=45),
            accreditation_date=today + timedelta(days=200),
            notes="1-й пост. Опыт работы 8 лет."
        ),
        Staff(
            full_name="Кузнецова Мария Петровна",
            position="Медицинская сестра палатная",
            rate=1.0,
            phone="+7 (916) 345-67-03",
            email="kuznetsova.mp@hospital.ru",
            med_checkup_date=today + timedelta(days=15),  # Скоро медосмотр!
            accreditation_date=today + timedelta(days=400),
            notes="2-й пост."
        ),
        Staff(
            full_name="Васильева Анна Дмитриевна",
            position="Медицинская сестра процедурной",
            rate=1.0,
            phone="+7 (916) 456-78-04",
            email="vasilieva.ad@hospital.ru",
            med_checkup_date=today + timedelta(days=90),
            accreditation_date=today + timedelta(days=25), # Скоро окончание аккредитации!
            notes="Процедурный кабинет. Допуск к работе с НС и ПВ."
        ),
        Staff(
            full_name="Морозова Татьяна Николаевна",
            position="Медицинская сестра перевязочной",
            rate=1.0,
            phone="+7 (916) 567-89-05",
            email="morozova.tn@hospital.ru",
            med_checkup_date=today + timedelta(days=180),
            accreditation_date=today + timedelta(days=500),
            notes="Чистая и гнойная перевязочные."
        ),
        Staff(
            full_name="Новикова Светлана Ивановна",
            position="Медицинская сестра палатная",
            rate=1.0,
            phone="+7 (916) 678-90-06",
            email="novikova.si@hospital.ru",
            med_checkup_date=today + timedelta(days=210),
            accreditation_date=today + timedelta(days=150),
            notes="Суточный график."
        ),
        Staff(
            full_name="Федорова Ирина Александровна",
            position="Младшая медицинская сестра",
            rate=1.0,
            phone="+7 (916) 789-01-07",
            email="fedorova.ia@hospital.ru",
            med_checkup_date=today + timedelta(days=60),
            accreditation_date=today + timedelta(days=600),
            notes="Уход за тяжелобольными."
        )
    ]
    db.add_all(staff_members)
    db.commit()

    # 3. Schedule for current month (current week / month preview)
    # Generate schedule entries for current month for the first few staff members
    cur_year = today.year
    cur_month = today.month
    days_in_month = 30
    
    cycle = ["Д", "Н", "В", "В"]
    for idx, s in enumerate(staff_members[1:]): # skip head nurse from shift cycle
        offset = idx * 2
        for d in range(1, days_in_month + 1):
            try:
                shift_date = date(cur_year, cur_month, d)
            except ValueError:
                break
            code = cycle[(d + offset) % len(cycle)]
            hours = 12.0 if code in ("Д", "Н") else 0.0
            entry = ScheduleEntry(
                staff_id=s.id,
                date=shift_date,
                shift_code=code,
                hours=hours,
                is_confirmed=True
            )
            db.add(entry)
    db.commit()

    # 4. Medicines & Inventory
    meds = [
        Medicine(
            name="Цефтриаксон пор. д/ин 1.0 г",
            category="Антибиотики",
            form="флакон",
            unit="фл.",
            is_pku=False,
            min_threshold=30.0,
            storage_conditions="Сухое, защищенное от света (до 25°C)"
        ),
        Medicine(
            name="Дротаверин р-р д/ин 20 мг/мл 2 мл",
            category="Лекарственные препараты",
            form="ампула",
            unit="амп.",
            is_pku=False,
            min_threshold=20.0,
            storage_conditions="Защищенное от света (15-25°C)"
        ),
        Medicine(
            name="Гепарин натрия 5000 МЕ/мл 5 мл",
            category="Лекарственные препараты",
            form="флакон",
            unit="фл.",
            is_pku=False,
            min_threshold=15.0,
            storage_conditions="Холодильник (2-8°C)"
        ),
        Medicine(
            name="Морфин р-р д/ин 10 мг/мл 1 мл",
            category="ПКУ / Сильнодействующие",
            form="ампула",
            unit="амп.",
            is_pku=True,
            min_threshold=5.0,
            storage_conditions="Сейф ПКУ, учет по журналу"
        ),
        Medicine(
            name="Трамадол р-р д/ин 50 мг/мл 2 мл",
            category="ПКУ / Сильнодействующие",
            form="ампула",
            unit="амп.",
            is_pku=True,
            min_threshold=10.0,
            storage_conditions="Сейф ПКУ, под замок"
        ),
        Medicine(
            name="Натрия хлорид 0.9% 400 мл",
            category="Растворы и инфузии",
            form="флакон",
            unit="фл.",
            is_pku=False,
            min_threshold=40.0,
            storage_conditions="Комнатная (15-25°C)"
        ),
        Medicine(
            name="Глюкоза 5% 400 мл",
            category="Растворы и инфузии",
            form="флакон",
            unit="фл.",
            is_pku=False,
            min_threshold=25.0,
            storage_conditions="Комнатная (15-25°C)"
        ),
        Medicine(
            name="Шприц трехкомпонентный 5.0 мл с иглой",
            category="ИМН и расходники",
            form="штука",
            unit="шт.",
            is_pku=False,
            min_threshold=100.0,
            storage_conditions="Сухое помещение"
        ),
        Medicine(
            name="Перчатки смотровые нитриловые р-р M",
            category="ИМН и расходники",
            form="пара",
            unit="пар",
            is_pku=False,
            min_threshold=150.0,
            storage_conditions="Сухое помещение"
        ),
        Medicine(
            name="Система для инфузий ПК 21-01",
            category="ИМН и расходники",
            form="штука",
            unit="шт.",
            is_pku=False,
            min_threshold=50.0,
            storage_conditions="Сухое помещение"
        ),
    ]
    db.add_all(meds)
    db.commit()

    # Batches for medicines
    batches = [
        # Цефтриаксон (Нормальная партия + Подходящий к концу срок)
        InventoryBatch(
            medicine_id=meds[0].id,
            batch_number="CF-2024-08",
            expiry_date=today + timedelta(days=20), # СРОЧНО: осталось 20 дней!
            quantity=15.0,
            location="Процедурный кабинет",
            supplier_invoice="ТН-4412"
        ),
        InventoryBatch(
            medicine_id=meds[0].id,
            batch_number="CF-2025-01",
            expiry_date=today + timedelta(days=360),
            quantity=80.0,
            location="Склад старшей медсестры",
            supplier_invoice="ТН-5120"
        ),
        # Дротаверин
        InventoryBatch(
            medicine_id=meds[1].id,
            batch_number="DR-1092",
            expiry_date=today + timedelta(days=180),
            quantity=45.0,
            location="Пост №1",
            supplier_invoice="ТН-4901"
        ),
        # Гепарин
        InventoryBatch(
            medicine_id=meds[2].id,
            batch_number="GP-883",
            expiry_date=today + timedelta(days=95),
            quantity=18.0,
            location="Процедурный кабинет (Холодильник №1)",
            supplier_invoice="ТН-4850"
        ),
        # Морфин (ПКУ)
        InventoryBatch(
            medicine_id=meds[3].id,
            batch_number="MRF-04-24",
            expiry_date=today + timedelta(days=400),
            quantity=8.0,
            location="Сейф старшей медсестры",
            supplier_invoice="АПТ-СПЕЦ-12"
        ),
        # Трамадол (ПКУ)
        InventoryBatch(
            medicine_id=meds[4].id,
            batch_number="TRM-12-24",
            expiry_date=today + timedelta(days=280),
            quantity=24.0,
            location="Сейф старшей медсестры",
            supplier_invoice="АПТ-СПЕЦ-14"
        ),
        # Натрия хлорид
        InventoryBatch(
            medicine_id=meds[5].id,
            batch_number="NC-991",
            expiry_date=today + timedelta(days=500),
            quantity=120.0,
            location="Склад старшей медсестры",
            supplier_invoice="ТН-5190"
        ),
        # Глюкоза
        InventoryBatch(
            medicine_id=meds[6].id,
            batch_number="GL-440",
            expiry_date=today + timedelta(days=420),
            quantity=50.0,
            location="Склад старшей медсестры",
            supplier_invoice="ТН-5190"
        ),
        # Шприцы 5мл
        InventoryBatch(
            medicine_id=meds[7].id,
            batch_number="SYR-5-2024",
            expiry_date=today + timedelta(days=700),
            quantity=350.0,
            location="Склад старшей медсестры",
            supplier_invoice="ТН-5011"
        ),
        # Перчатки
        InventoryBatch(
            medicine_id=meds[8].id,
            batch_number="GLV-M-88",
            expiry_date=today + timedelta(days=600),
            quantity=400.0,
            location="Склад старшей медсестры",
            supplier_invoice="ТН-5011"
        ),
        # Системы
        InventoryBatch(
            medicine_id=meds[9].id,
            batch_number="INF-2024",
            expiry_date=today + timedelta(days=650),
            quantity=90.0,
            location="Процедурный кабинет",
            supplier_invoice="ТН-5011"
        ),
    ]
    db.add_all(batches)
    db.commit()

    # Initial Transactions
    trans1 = InventoryTransaction(
        medicine_id=meds[0].id,
        batch_id=batches[0].id,
        transaction_type="RECEIPT",
        quantity=30.0,
        from_location="Аптека больницы",
        to_location="Процедурный кабинет",
        document_ref="Накладная ТН-4412",
        performed_by="Смирнова Е.В.",
        reason_or_notes="Плановое пополнение отделения"
    )
    trans2 = InventoryTransaction(
        medicine_id=meds[0].id,
        batch_id=batches[0].id,
        transaction_type="DISPENSE",
        quantity=15.0,
        from_location="Процедурный кабинет",
        to_location="Пациенты отделения",
        document_ref="Лист назначений",
        performed_by="Васильева А.Д.",
        reason_or_notes="Антибактериальная терапия по назначению"
    )
    db.add_all([trans1, trans2])
    db.commit()

    # 5. Wards
    wards = [
        Ward(number="Палата 201", ward_type="Стандартная", gender="Мужская", bed_capacity=4, notes="Терапия"),
        Ward(number="Палата 202", ward_type="Стандартная", gender="Женская", bed_capacity=4, notes="Терапия"),
        Ward(number="Палата 203", ward_type="Стандартная", gender="Мужская", bed_capacity=3, notes="Кардиологический профиль"),
        Ward(number="Палата 204", ward_type="Стандартная", gender="Женская", bed_capacity=3, notes="Эндокринология"),
        Ward(number="Палата 205 (ПИТ)", ward_type="Интенсивная терапия", gender="Любой", bed_capacity=2, notes="Палата интенсивной терапии с мониторами"),
    ]
    db.add_all(wards)
    db.commit()

    # 6. Patients
    patients = [
        Patient(
            full_name="Соколов Андрей Викторович",
            history_number="ИБ-1042/26",
            admission_date=today - timedelta(days=4),
            ward_id=wards[0].id,
            bed_number=1,
            diagnosis="Внебольничная пневмония средней тяжести",
            attending_doctor="д-р Смирнов К.А.",
            diet_table="Стол № 15 (Общий)",
            status="Лечится"
        ),
        Patient(
            full_name="Михайлов Сергей Иванович",
            history_number="ИБ-1055/26",
            admission_date=today - timedelta(days=2),
            ward_id=wards[0].id,
            bed_number=2,
            diagnosis="Гипертоническая болезнь III ст., криз",
            attending_doctor="д-р Петрова Н.В.",
            diet_table="Стол № 10 (Гипонатриевый)",
            status="Лечится"
        ),
        Patient(
            full_name="Ковалева Марина Сергеевна",
            history_number="ИБ-1011/26",
            admission_date=today - timedelta(days=6),
            ward_id=wards[1].id,
            bed_number=1,
            diagnosis="Хронический холецистит, обострение",
            attending_doctor="д-р Смирнов К.А.",
            diet_table="Стол № 5 (Печеночный)",
            status="Лечится"
        ),
        Patient(
            full_name="Семенова Галина Петровна",
            history_number="ИБ-1060/26",
            admission_date=today - timedelta(days=1),
            ward_id=wards[1].id,
            bed_number=2,
            diagnosis="Сахарный диабет 2 типа, декомпенсация",
            attending_doctor="д-р Петрова Н.В.",
            diet_table="Стол № 9 (Диабетический)",
            status="Лечится"
        ),
        Patient(
            full_name="Григорьев Артем Юрьевич",
            history_number="ИБ-1070/26",
            admission_date=today,
            ward_id=wards[4].id,
            bed_number=1,
            diagnosis="Острый коронарный синдром",
            attending_doctor="д-р Петрова Н.В.",
            diet_table="Стол № 10 (Гипонатриевый)",
            status="Лечится"
        ),
    ]
    db.add_all(patients)
    db.commit()

    # 7. Sanitation Schedules
    sanitation = [
        SanitationSchedule(
            room_name="Процедурный кабинет",
            activity_type="Генеральная уборка",
            scheduled_date=today + timedelta(days=2),
            disinfectant="Дезинбак 2%",
            responsible_person="Васильева А.Д.",
            status="Запланировано",
            notes="Мойка потолков, стен, жалюзи, оборудования"
        ),
        SanitationSchedule(
            room_name="Перевязочная",
            activity_type="Генеральная уборка",
            scheduled_date=today - timedelta(days=1),
            completed_date=today - timedelta(days=1),
            disinfectant="Аламинол 3%",
            responsible_person="Морозова Т.Н.",
            status="Выполнено",
            notes="Проведена полная санобработка, кварцевание 60 мин"
        ),
        SanitationSchedule(
            room_name="Палата 205 (ПИТ)",
            activity_type="Кварцевание и текущая дезинфекция",
            scheduled_date=today,
            disinfectant="Астрадез 0.5%",
            responsible_person="Иванова О.С.",
            status="Запланировано",
            lamp_hours_added=2.0,
            notes="Работа облучателя-рециркулятора Дезар-7"
        )
    ]
    db.add_all(sanitation)
    db.commit()

    db.close()
    print("Database seeding completed successfully!")

if __name__ == "__main__":
    init_db()
