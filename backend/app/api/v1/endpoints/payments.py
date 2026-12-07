from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import record_audit_log, require_roles
from app.core.rate_limit import rate_limit
from app.models.platform import Invoice, Payment, User
from app.schemas.platform import BillplzInitiateRequest
from app.services.billplz import initiate_billplz_payment, process_billplz_callback

router = APIRouter(prefix="/payments", tags=["Billplz Payments"])


@router.post("/billplz/initiate", dependencies=[Depends(rate_limit(20, 60))])
def create_billplz_payment(payload: BillplzInitiateRequest, request: Request, db: Session = Depends(get_db)):
    try:
        result = initiate_billplz_payment(db, order_type=payload.order_type, order_number=payload.order_number.strip().upper(), idempotency_key=payload.idempotency_key)
        record_audit_log(db, action="billplz_payment_initiated", resource_type="payment", resource_id=result.get("payment_reference"), ip_address=request.client.host if request.client else None)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/billplz/callback")
async def billplz_webhook_callback(request: Request, db: Session = Depends(get_db)):
    content_type = request.headers.get("content-type", "")
    payload: Dict[str, Any] = await request.json() if "application/json" in content_type else dict(await request.form())
    try:
        result = process_billplz_callback(db, payload)
        record_audit_log(db, action="billplz_webhook_verified", resource_type="payment", resource_id=result.get("payment_reference"), ip_address=request.client.host if request.client else None)
        return result
    except PermissionError as exc:
        record_audit_log(db, action="billplz_webhook_tamper_rejected", resource_type="payment", resource_id=str(payload.get("id", "unknown")), ip_address=request.client.host if request.client else None, details=str(exc), status_label="denied")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/transactions")
def list_payment_transactions(admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    payments = db.query(Payment).order_by(Payment.created_at.desc()).all()
    invoices = {inv.id: inv for inv in db.query(Invoice).all()}
    return [
        {
            "id": p.id, "payment_reference": p.payment_reference, "billplz_bill_id": p.billplz_bill_id,
            "invoice_number": invoices[p.invoice_id].invoice_number if p.invoice_id in invoices else None,
            "order_number": invoices[p.invoice_id].reference_order_number if p.invoice_id in invoices else None,
            "amount_myr": float(p.amount_myr), "status": p.status, "signature_verified": p.signature_verified,
            "reconciled": p.reconciled, "created_at": p.created_at.isoformat(),
        }
        for p in payments
    ]


@router.post("/reconcile")
def reconcile_payments(request: Request, admin_user: User = Depends(require_roles("admin", "super_admin")), db: Session = Depends(get_db)):
    payments = db.query(Payment).all()
    reconciled_count = 0
    discrepancies = []
    for p in payments:
        inv = db.query(Invoice).filter(Invoice.id == p.invoice_id).first() if p.invoice_id else None
        if p.status == "paid" and p.signature_verified and inv and inv.status == "paid":
            if not p.reconciled:
                p.reconciled = True
                reconciled_count += 1
        elif p.status == "paid" and not p.signature_verified:
            discrepancies.append({"payment_reference": p.payment_reference, "issue": "Paid without verified signature"})
    db.commit()
    return {"reconciled_newly": reconciled_count, "total_payments": len(payments), "discrepancies": discrepancies}
