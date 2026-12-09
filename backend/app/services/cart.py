from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CartItem
from app.schemas import CartItemOut, CartOut, ProductOut


def get_cart_items(db: Session, user_id: int) -> list[CartItem]:
    stmt = select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.id)
    return list(db.scalars(stmt))


def cart_total(items: list[CartItem]) -> Decimal:
    return sum((i.product.price * i.quantity for i in items), Decimal("0"))


def build_cart_out(items: list[CartItem]) -> CartOut:
    return CartOut(
        items=[
            CartItemOut(
                product=ProductOut.model_validate(i.product),
                quantity=i.quantity,
                line_total=i.product.price * i.quantity,
            )
            for i in items
        ],
        total=cart_total(items),
        count=sum(i.quantity for i in items),
    )
