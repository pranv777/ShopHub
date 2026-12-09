from decimal import Decimal

from app.models import Order
from app.schemas import OrderItemOut, OrderOut


def order_to_out(
    order: Order, *, seller_id: int | None = None, include_customer: bool = False
) -> OrderOut:
    """Serialize an order. With seller_id, only that seller's line items (and subtotal) are shown."""
    items = [i for i in order.items if seller_id is None or i.seller_id == seller_id]
    if seller_id is None:
        total = order.total_amount
    else:
        total = sum((i.price * i.quantity for i in items), Decimal("0"))
    return OrderOut(
        id=order.id,
        status=order.status,
        total_amount=total,
        currency=order.currency,
        created_at=order.created_at,
        razorpay_order_id=order.razorpay_order_id,
        razorpay_payment_id=order.razorpay_payment_id,
        items=[OrderItemOut.model_validate(i) for i in items],
        customer_name=order.user.name if include_customer else None,
        customer_email=order.user.email if include_customer else None,
    )
