from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

from app.deps import CustomerUser, DbSession
from app.models import CartItem, Product
from app.schemas import CartItemIn, CartOut, CartQuantityUpdate
from app.services.cart import build_cart_out, get_cart_items

router = APIRouter(prefix="/cart", tags=["cart"])


def _find_item(db: DbSession, user_id: int, product_id: int) -> CartItem | None:
    return db.scalar(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id)
    )


@router.get("", response_model=CartOut)
def get_cart(user: CustomerUser, db: DbSession) -> CartOut:
    return build_cart_out(get_cart_items(db, user.id))


@router.post("/items", response_model=CartOut)
def add_to_cart(payload: CartItemIn, user: CustomerUser, db: DbSession) -> CartOut:
    if db.get(Product, payload.product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    item = _find_item(db, user.id, payload.product_id)
    if item is None:
        db.add(CartItem(user_id=user.id, product_id=payload.product_id, quantity=payload.quantity))
    else:
        item.quantity = min(item.quantity + payload.quantity, 99)
    db.commit()
    return build_cart_out(get_cart_items(db, user.id))


@router.put("/items/{product_id}", response_model=CartOut)
def update_quantity(
    product_id: int, payload: CartQuantityUpdate, user: CustomerUser, db: DbSession
) -> CartOut:
    item = _find_item(db, user.id, product_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not in cart")
    item.quantity = payload.quantity
    db.commit()
    return build_cart_out(get_cart_items(db, user.id))


@router.delete("/items/{product_id}", response_model=CartOut)
def remove_from_cart(product_id: int, user: CustomerUser, db: DbSession) -> CartOut:
    item = _find_item(db, user.id, product_id)
    if item is not None:
        db.delete(item)
        db.commit()
    return build_cart_out(get_cart_items(db, user.id))


@router.delete("", response_model=CartOut)
def clear_cart(user: CustomerUser, db: DbSession) -> CartOut:
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return build_cart_out([])
