import secrets
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from app.core.database import get_db
from app.core.deps import get_optional_user
from app.core.rate_limit import rate_limit
from app.models.platform import MarketplaceOrder, OrderItem, Product, User
from app.schemas.platform import MarketplaceOrderCreate

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


@router.post("/orders", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit(20, 60))])
def create_marketplace_order(payload: MarketplaceOrderCreate, current_user: Optional[User] = Depends(get_optional_user), db: Session = Depends(get_db)):
    subtotal = Decimal("0.00")
    line_items = []
    for item in payload.items:
        product = db.query(Product).filter(Product.id == item.product_id, Product.approval_status == "approved", Product.status == "active").first()
        if not product:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Product ID {item.product_id} is unavailable.")
        if product.stock_qty < item.quantity:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Insufficient stock for {product.name}.")
        unit_price = Decimal(str(product.price_myr))
        line_total = unit_price * item.quantity
        subtotal += line_total
        line_items.append((product, item.quantity, unit_price, line_total))

    order_num = f"MKT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    order = MarketplaceOrder(
        order_number=order_num, user_id=current_user.id if current_user else None,
        customer_name=payload.customer_name.strip(), customer_email=payload.customer_email.strip().lower(),
        customer_phone=payload.customer_phone.strip(), shipping_address=payload.shipping_address.strip(),
        notes=payload.notes, subtotal_myr=subtotal, total_myr=subtotal,
    )
    db.add(order)
    db.flush()
    for product, qty, unit_price, line_total in line_items:
        product.stock_qty -= qty
        db.add(OrderItem(order_id=order.id, product_id=product.id, product_name_snapshot=product.name, unit_price_myr=unit_price, quantity=qty, line_total_myr=line_total))
    db.commit()
    return {"order_number": order.order_number, "total_myr": float(order.total_myr), "order_status": order.order_status, "payment_status": order.payment_status}


@router.get("/orders/{order_number}")
def track_marketplace_order(order_number: str, db: Session = Depends(get_db)):
    order = db.query(MarketplaceOrder).options(joinedload(MarketplaceOrder.items)).filter(MarketplaceOrder.order_number == order_number.strip().upper()).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return {
        "order_number": order.order_number, "customer_name": order.customer_name, "total_myr": float(order.total_myr),
        "order_status": order.order_status, "payment_status": order.payment_status,
        "items": [{"product_name": i.product_name_snapshot, "unit_price_myr": float(i.unit_price_myr), "quantity": i.quantity, "line_total_myr": float(i.line_total_myr)} for i in order.items],
    }
