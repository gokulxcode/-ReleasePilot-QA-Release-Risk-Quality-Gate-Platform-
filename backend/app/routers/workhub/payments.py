import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.middleware.chaos import ACTIVE_CHAOS
from backend.app.models.models import Order, Payment, User

router = APIRouter(prefix="/payments", tags=["WorkHub Payments & Checkout"])

class CartItem(BaseModel):
    id: str
    name: str
    price: float
    quantity: int

class CartCalculateRequest(BaseModel):
    items: List[CartItem]

class CartCalculateResponse(BaseModel):
    items_count: int
    subtotal: float
    tax: float
    discount: float
    total: float
    calculation_breakdown: List[dict]

class CheckoutRequest(BaseModel):
    items: List[CartItem]
    idempotency_key: Optional[str] = None
    payment_method: str = "CREDIT_CARD"

class CheckoutResponse(BaseModel):
    order_id: int
    status: str
    total_amount: float
    transaction_id: str
    idempotent_replay: bool
    message: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.post("/calculate-cart", response_model=CartCalculateResponse)
def calculate_cart_total(payload: CartCalculateRequest):
    subtotal = sum(item.price * item.quantity for item in payload.items)
    tax = 0.0
    discount = 0.0
    
    breakdown = [
        {"item": item.name, "price": item.price, "qty": item.quantity, "line_total": item.price * item.quantity}
        for item in payload.items
    ]

    total = subtotal + tax - discount

    # DEMO INJECTION: Cart Calculation Mismatch Bug (e.g. 100+200+300 = 600, but returns 700!)
    if ACTIVE_CHAOS.get("cart_mismatch"):
        # Injected backend logic glitch: phantom surcharge / stale calculation
        total = total + 100.0
        breakdown.append({"item": "UNEXPECTED_LEGACY_SURCHARGE", "price": 100.0, "qty": 1, "line_total": 100.0})

    return {
        "items_count": len(payload.items),
        "subtotal": round(subtotal, 2),
        "tax": round(tax, 2),
        "discount": round(discount, 2),
        "total": round(total, 2),
        "calculation_breakdown": breakdown
    }

@router.post("/checkout", response_model=CheckoutResponse)
def checkout_order(
    payload: CheckoutRequest,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_id = token_user.get("user_id")

    if not payload.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_CART", "message": "Cart cannot be empty for checkout"}
        )

    # 1. Idempotency Check
    if payload.idempotency_key:
        existing_order = db.query(Order).filter(
            Order.idempotency_key == payload.idempotency_key,
            Order.user_id == user_id
        ).first()
        if existing_order:
            existing_payment = db.query(Payment).filter(Payment.order_id == existing_order.id).first()
            return {
                "order_id": existing_order.id,
                "status": existing_order.status,
                "total_amount": existing_order.total_amount,
                "transaction_id": existing_payment.transaction_id if existing_payment else f"TXN-{existing_order.id}",
                "idempotent_replay": True,
                "message": "Idempotent request recognized: Returned existing processed transaction."
            }

    # 2. Calculate Total
    subtotal = sum(item.price * item.quantity for item in payload.items)
    total = subtotal
    if ACTIVE_CHAOS.get("cart_mismatch"):
        total = total + 100.0

    # 3. Create Order
    new_order = Order(
        user_id=user_id,
        items_json=json.dumps([item.model_dump() for item in payload.items]),
        subtotal=subtotal,
        tax=0.0,
        total_amount=total,
        status="PAID",
        idempotency_key=payload.idempotency_key
    )
    db.add(new_order)
    db.commit()
    db.refresh(new_order)

    # 4. Create Payment record
    txn_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
    new_payment = Payment(
        order_id=new_order.id,
        amount=total,
        status="SUCCESS",
        transaction_id=txn_id,
        provider="MockGateway"
    )
    db.add(new_payment)
    db.commit()

    return {
        "order_id": new_order.id,
        "status": "PAID",
        "total_amount": new_order.total_amount,
        "transaction_id": txn_id,
        "idempotent_replay": False,
        "message": "Order placed and payment charged successfully."
    }
