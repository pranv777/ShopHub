import time

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

from app.config import get_settings
from app.deps import CustomerUser, DbSession
from app.models import CartItem, Order, OrderItem, OrderStatus
from app.schemas import CreatePaymentOrderOut, OrderOut, PaymentVerifyIn
from app.services import razorpay_service
from app.services.cart import cart_total, get_cart_items
from app.services.orders import order_to_out

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/create-order", response_model=CreatePaymentOrderOut)
def create_payment_order(user: CustomerUser, db: DbSession) -> CreatePaymentOrderOut:
    """Price the cart on the server (never trust client totals) and open a Razorpay order."""
    items = get_cart_items(db, user.id)
    if not items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    total = cart_total(items)
    amount_paise = int((total * 100).to_integral_value())
    rz_order = razorpay_service.create_order(
        amount_paise, receipt=f"rcpt_{user.id}_{int(time.time())}"
    )

    order = Order(
        user_id=user.id,
        total_amount=total,
        currency="INR",
        status=OrderStatus.PENDING_PAYMENT.value,
        razorpay_order_id=rz_order["id"],
    )
    order.items = [
        OrderItem(
            product_id=i.product_id,
            seller_id=i.product.seller_id,
            name=i.product.name,
            price=i.product.price,
            quantity=i.quantity,
            image_url=i.product.image_url,
        )
        for i in items
    ]
    db.add(order)
    db.commit()
    db.refresh(order)
    return CreatePaymentOrderOut(
        order_id=order.id,
        razorpay_order_id=order.razorpay_order_id,
        amount=amount_paise,
        currency="INR",
        key_id=get_settings().razorpay_key_id,
    )


@router.post("/verify", response_model=OrderOut)
def verify_payment(payload: PaymentVerifyIn, user: CustomerUser, db: DbSession) -> OrderOut:
    """Verify the Razorpay signature; only then mark the order paid and clear the cart."""
    order = db.scalar(
        select(Order).where(
            Order.razorpay_order_id == payload.razorpay_order_id, Order.user_id == user.id
        )
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status != OrderStatus.PENDING_PAYMENT.value:
        return order_to_out(order)  # already processed (idempotent)

    if not razorpay_service.verify_signature(
        payload.razorpay_order_id, payload.razorpay_payment_id, payload.razorpay_signature
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payment signature"
        )

    order.status = OrderStatus.PAID.value
    order.razorpay_payment_id = payload.razorpay_payment_id
    order.razorpay_signature = payload.razorpay_signature
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    db.refresh(order)
    return order_to_out(order)
