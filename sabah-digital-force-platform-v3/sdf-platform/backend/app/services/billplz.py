import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional
import urllib.parse
import urllib.request
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.platform import Invoice, MarketplaceOrder, Payment, ServiceOrder


def compute_billplz_x_signature(payload: Dict[str, Any], x_signature_key: str) -> str:
    filtered = {k: ("" if v is None else str(v)) for k, v in payload.items() if k != "x_signature"}
    source_string = "|".join(f"{k}{filtered[k]}" for k in sorted(filtered.keys()))
    return hmac.new(x_signature_key.encode("utf-8"), source_string.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_billplz_x_signature(payload: Dict[str, Any], x_signature_key: str) -> bool:
    provided = str(payload.get("x_signature", "")).strip()
    if not provided or not x_signature_key:
        return False
    expected = compute_billplz_x_signature(payload, x_signature_key)
    return hmac.compare_digest(expected.lower(), provided.lower())


def initiate_billplz_payment(
    db: Session, *, order_type: str, order_number: str, idempotency_key: Optional[str] = None
) -> Dict[str, Any]:
    settings = get_settings()
    idem_key = idempotency_key or f"sdf-pay-{order_type}-{order_number}"

    existing = db.query(Payment).filter(Payment.idempotency_key == idem_key).first()
    if existing:
        return {
            "payment_reference": existing.payment_reference,
            "status": existing.status,
            "billplz_bill_id": existing.billplz_bill_id,
            "billplz_url": existing.billplz_url,
            "amount_myr": float(existing.amount_myr),
            "sandbox_mode": settings.BILLPLZ_SANDBOX,
            "gateway_configured": settings.billplz_configured,
            "message": "Existing payment session retrieved (idempotent).",
        }

    if order_type == "marketplace_order":
        order = db.query(MarketplaceOrder).filter(MarketplaceOrder.order_number == order_number).first()
        if not order:
            raise ValueError("Marketplace order not found.")
        amount = Decimal(str(order.total_myr))
        customer_name = order.customer_name
        customer_email = order.customer_email
        description = f"SDF Marketplace Order {order.order_number}"
    else:
        order = db.query(ServiceOrder).filter(ServiceOrder.order_number == order_number).first()
        if not order:
            raise ValueError("Service order not found.")
        if order.quoted_amount_myr is None or Decimal(str(order.quoted_amount_myr)) <= 0:
            raise ValueError("Service order quote amount must be configured by Admin before payment.")
        amount = Decimal(str(order.quoted_amount_myr))
        customer_name = order.customer_name
        customer_email = order.customer_email
        description = f"SDF Digital Service Order {order.order_number}"

    invoice = db.query(Invoice).filter(Invoice.reference_order_number == order_number).first()
    if not invoice:
        invoice = Invoice(
            invoice_number=f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}",
            order_type=order_type,
            reference_order_number=order_number,
            customer_name=customer_name,
            customer_email=customer_email,
            amount_myr=amount,
            status="unpaid",
        )
        db.add(invoice)
        db.flush()

    pay_ref = f"PAY-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
    payment = Payment(
        payment_reference=pay_ref,
        idempotency_key=idem_key,
        invoice_id=invoice.id,
        gateway="billplz",
        billplz_collection_id=settings.BILLPLZ_COLLECTION_ID or None,
        amount_myr=amount,
        status="initiated",
    )

    if not settings.billplz_configured:
        payment.status = "sandbox_unconfigured"
        db.add(payment)
        db.commit()
        return {
            "payment_reference": payment.payment_reference,
            "invoice_number": invoice.invoice_number,
            "status": "sandbox_unconfigured",
            "billplz_bill_id": None,
            "billplz_url": None,
            "amount_myr": float(amount),
            "sandbox_mode": settings.BILLPLZ_SANDBOX,
            "gateway_configured": False,
            "message": "Order and invoice recorded. Live Billplz redirect requires valid BILLPLZ_API_KEY and BILLPLZ_COLLECTION_ID.",
        }

    amount_sen = int((amount * 100).to_integral_value())
    form_data = urllib.parse.urlencode(
        {
            "collection_id": settings.BILLPLZ_COLLECTION_ID,
            "email": customer_email,
            "name": customer_name,
            "amount": str(amount_sen),
            "callback_url": f"{settings.PUBLIC_BASE_URL}/api/v1/payments/billplz/callback",
            "redirect_url": f"{settings.PUBLIC_BASE_URL}/pages/checkout.html?order={order_number}&payment_ref={pay_ref}",
            "description": description[:200],
            "reference_1_label": "Order Number",
            "reference_1": order_number,
            "reference_2_label": "Payment Ref",
            "reference_2": pay_ref,
        }
    ).encode("utf-8")

    auth_token = base64.b64encode(f"{settings.BILLPLZ_API_KEY}:".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        f"{settings.billplz_base_url}/bills",
        data=form_data,
        headers={"Authorization": f"Basic {auth_token}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        payment.billplz_bill_id = body.get("id")
        payment.billplz_url = body.get("url")
        payment.status = "pending"
        db.add(payment)
        db.commit()
        return {
            "payment_reference": payment.payment_reference,
            "invoice_number": invoice.invoice_number,
            "status": payment.status,
            "billplz_bill_id": payment.billplz_bill_id,
            "billplz_url": payment.billplz_url,
            "amount_myr": float(amount),
            "sandbox_mode": settings.BILLPLZ_SANDBOX,
            "gateway_configured": True,
            "message": "Billplz bill created successfully.",
        }
    except Exception as exc:
        payment.status = "gateway_error"
        payment.webhook_payload = json.dumps({"error": str(exc)})
        db.add(payment)
        db.commit()
        raise ValueError(f"Billplz API communication error: {exc}")


def process_billplz_callback(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    settings = get_settings()
    if not verify_billplz_x_signature(payload, settings.BILLPLZ_X_SIGNATURE_KEY):
        raise PermissionError("Invalid Billplz X-Signature.")

    bill_id = str(payload.get("id", "")).strip()
    ref_2 = str(payload.get("reference_2", "")).strip()
    paid_flag = str(payload.get("paid", "")).lower() == "true"

    payment = None
    if bill_id:
        payment = db.query(Payment).filter(Payment.billplz_bill_id == bill_id).first()
    if not payment and ref_2:
        payment = db.query(Payment).filter(Payment.payment_reference == ref_2).first()
    if not payment:
        raise ValueError("Matching payment record not found for callback.")

    if payment.status == "paid" and payment.signature_verified:
        return {"status": "already_processed", "payment_reference": payment.payment_reference}

    payment.signature_verified = True
    payment.webhook_payload = json.dumps(payload)
    if bill_id and not payment.billplz_bill_id:
        payment.billplz_bill_id = bill_id

    if paid_flag:
        payment.status = "paid"
        if payment.invoice_id:
            invoice = db.query(Invoice).filter(Invoice.id == payment.invoice_id).first()
            if invoice:
                invoice.status = "paid"
                invoice.paid_at = datetime.now(timezone.utc)
                if invoice.order_type == "marketplace_order":
                    m_order = db.query(MarketplaceOrder).filter(MarketplaceOrder.order_number == invoice.reference_order_number).first()
                    if m_order:
                        m_order.payment_status = "paid"
                        m_order.order_status = "confirmed"
                elif invoice.order_type == "service_order":
                    s_order = db.query(ServiceOrder).filter(ServiceOrder.order_number == invoice.reference_order_number).first()
                    if s_order:
                        s_order.payment_status = "paid"
                        s_order.order_status = "in_progress"
    else:
        payment.status = "failed"

    db.commit()
    return {"status": payment.status, "payment_reference": payment.payment_reference}
