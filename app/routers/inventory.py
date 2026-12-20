from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_

from ..database import get_db
from ..models import Medicine, InventoryBatch, InventoryTransaction

router = APIRouter(prefix="/inventory", tags=["inventory"])

@router.get("", response_class=HTMLResponse)
def get_inventory(
    request: Request,
    search: str = Query(None),
    category: str = Query(None),
    filter: str = Query(None),
    db: Session = Depends(get_db)
):
    from ..main import templates
    today = date.today()

    query = db.query(Medicine)

    if category:
        query = query.filter(Medicine.category == category)
    
    if filter == "pku":
        query = query.filter(Medicine.is_pku == True)

    medicines = query.order_by(Medicine.name.asc()).all()

    # Preload batches and calculate totals
    medicine_items = []
    sixty_days = today + timedelta(days=60)

    for med in medicines:
        batches = med.batches
        
        # Apply search on medicine name or batch number
        if search:
            search_lower = search.lower()
            matches_name = search_lower in med.name.lower()
            matches_batch = any(search_lower in b.batch_number.lower() for b in batches)
            if not (matches_name or matches_batch):
                continue

        total_qty = sum(b.quantity for b in batches)
        is_low_stock = total_qty <= med.min_threshold
        has_expiring = any(b.expiry_date <= sixty_days and b.quantity > 0 for b in batches)

        if filter == "low_stock" and not is_low_stock:
            continue
        if filter == "expiring" and not has_expiring:
            continue

        medicine_items.append({
            "med": med,
            "batches": batches,
            "total_qty": total_qty,
            "is_low_stock": is_low_stock,
            "has_expiring": has_expiring
        })

    # Available categories for dropdown
    categories = [
        "Лекарственные препараты", "Антибиотики", 
        "Растворы и инфузии", "ПКУ / Сильнодействующие", 
        "Перевязочные материалы", "ИМН и расходники"
    ]

    all_medicines_list = db.query(Medicine).order_by(Medicine.name.asc()).all()
    all_active_batches = db.query(InventoryBatch).filter(InventoryBatch.quantity > 0).all()

    alert_msg = request.query_params.get("alert_msg")
    alert_type = request.query_params.get("alert_type", "success")

    return templates.TemplateResponse(
        request=request,
        name="inventory/index.html",
        context={
            "active_page": "inventory",
            "today": today,
            "medicine_items": medicine_items,
            "categories": categories,
            "selected_category": category or "",
            "selected_filter": filter or "",
            "search_query": search or "",
            "all_medicines_list": all_medicines_list,
            "all_active_batches": all_active_batches,
            "alert_msg": alert_msg,
            "alert_type": alert_type,
        }
    )

@router.post("/receipt")
def post_receipt(
    medicine_id: int = Form(...),
    batch_number: str = Form(...),
    expiry_date: str = Form(...),
    quantity: float = Form(...),
    location: str = Form("Склад старшей медсестры"),
    supplier_invoice: str = Form(None),
    performed_by: str = Form("Смирнова Е.В."),
    db: Session = Depends(get_db)
):
    exp_date = datetime.strptime(expiry_date, "%Y-%m-%d").date()

    # Find existing batch with same series and location, or create new
    batch = db.query(InventoryBatch).filter(
        InventoryBatch.medicine_id == medicine_id,
        InventoryBatch.batch_number == batch_number,
        InventoryBatch.location == location
    ).first()

    if batch:
        batch.quantity += quantity
        batch.expiry_date = exp_date
        if supplier_invoice:
            batch.supplier_invoice = supplier_invoice
    else:
        batch = InventoryBatch(
            medicine_id=medicine_id,
            batch_number=batch_number,
            expiry_date=exp_date,
            quantity=quantity,
            location=location,
            supplier_invoice=supplier_invoice,
            receipt_date=date.today()
        )
        db.add(batch)
        db.flush()

    transaction = InventoryTransaction(
        medicine_id=medicine_id,
        batch_id=batch.id,
        transaction_type="RECEIPT",
        quantity=quantity,
        to_location=location,
        document_ref=supplier_invoice or "Приходная накладная",
        performed_by=performed_by,
        reason_or_notes="Поступление в отделение"
    )
    db.add(transaction)
    db.commit()

    return RedirectResponse(
        url="/inventory?alert_msg=Партия успешно оприходована в остатки отделения&alert_type=success", 
        status_code=303
    )

@router.post("/dispense")
def post_dispense(
    batch_id: int = Form(...),
    transaction_type: str = Form(...), # DISPENSE, TRANSFER, WRITE_OFF
    quantity: float = Form(...),
    document_ref: str = Form(None),
    to_location: str = Form(None),
    reason_or_notes: str = Form(None),
    db: Session = Depends(get_db)
):
    batch = db.query(InventoryBatch).filter(InventoryBatch.id == batch_id).first()
    if not batch:
        return RedirectResponse(url="/inventory?alert_msg=Партия не найдена&alert_type=danger", status_code=303)

    if quantity > batch.quantity:
        return RedirectResponse(
            url=f"/inventory?alert_msg=Недостаточно остатка в партии ({batch.quantity} < {quantity})&alert_type=danger", 
            status_code=303
        )

    batch.quantity -= quantity

    transaction = InventoryTransaction(
        medicine_id=batch.medicine_id,
        batch_id=batch.id,
        transaction_type=transaction_type,
        quantity=quantity,
        from_location=batch.location,
        to_location=to_location,
        document_ref=document_ref or ("Акт списания" if transaction_type == "WRITE_OFF" else "Расходный лист"),
        performed_by="Смирнова Е.В.",
        reason_or_notes=reason_or_notes
    )
    db.add(transaction)
    db.commit()

    action_text = "списана" if transaction_type == "WRITE_OFF" else "выдана"
    return RedirectResponse(
        url=f"/inventory?alert_msg=Операция успешно выполнена ({quantity} {action_text})&alert_type=success", 
        status_code=303
    )

@router.post("/medicines/new")
def post_new_medicine(
    name: str = Form(...),
    category: str = Form(...),
    form: str = Form(None),
    unit: str = Form("шт."),
    min_threshold: float = Form(10.0),
    storage_conditions: str = Form("Комнатная (15-25°C)"),
    is_pku: bool = Form(False),
    db: Session = Depends(get_db)
):
    med = Medicine(
        name=name,
        category=category,
        form=form,
        unit=unit,
        min_threshold=min_threshold,
        storage_conditions=storage_conditions,
        is_pku=is_pku
    )
    db.add(med)
    db.commit()

    return RedirectResponse(
        url="/inventory?alert_msg=Новое наименование успешно внесено в номенклатуру&alert_type=success", 
        status_code=303
    )

@router.get("/pku", response_class=HTMLResponse)
def get_pku_journal(
    request: Request,
    medicine_id: int = Query(None),
    db: Session = Depends(get_db)
):
    from ..main import templates
    pku_medicines = db.query(Medicine).filter(Medicine.is_pku == True).all()

    current_med = None
    if medicine_id:
        current_med = db.query(Medicine).filter(Medicine.id == medicine_id, Medicine.is_pku == True).first()
    
    if not current_med and pku_medicines:
        current_med = pku_medicines[0]

    current_stock = 0
    pku_history = []

    if current_med:
        current_stock = sum(b.quantity for b in current_med.batches)
        # Transactions for this med
        raw_txs = db.query(InventoryTransaction)\
            .filter(InventoryTransaction.medicine_id == current_med.id)\
            .order_by(InventoryTransaction.created_at.asc())\
            .all()

        running = 0.0
        for tx in raw_txs:
            if tx.transaction_type == "RECEIPT":
                running += tx.quantity
            else:
                running -= tx.quantity
            pku_history.append({
                "date": tx.created_at,
                "document_ref": tx.document_ref,
                "transaction_type": tx.transaction_type,
                "quantity": tx.quantity,
                "running_balance": running,
                "performed_by": tx.performed_by,
                "reason_or_notes": tx.reason_or_notes,
                "to_location": tx.to_location
            })

    return templates.TemplateResponse(
        request=request,
        name="inventory/pku.html",
        context={
            "active_page": "pku",
            "pku_medicines": pku_medicines,
            "current_med": current_med,
            "current_stock": current_stock,
            "pku_history": pku_history
        }
    )

@router.get("/print", response_class=HTMLResponse)
def print_inventory(
    request: Request,
    category: str = Query(None),
    filter: str = Query(None),
    db: Session = Depends(get_db)
):
    from ..main import templates
    query = db.query(Medicine)
    if category:
        query = query.filter(Medicine.category == category)
    if filter == "pku":
        query = query.filter(Medicine.is_pku == True)
    
    medicines = query.order_by(Medicine.name.asc()).all()
    items = []
    for med in medicines:
        batches = [b for b in med.batches if b.quantity > 0]
        if batches:
            items.append({"med": med, "batches": batches})

    return templates.TemplateResponse(
        request=request,
        name="inventory/print.html",
        context={
            "today": date.today(),
            "items": items
        }
    )
