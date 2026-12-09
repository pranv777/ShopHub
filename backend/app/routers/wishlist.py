from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import CustomerUser, DbSession
from app.models import Product, WishlistItem
from app.schemas import ProductOut

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


def _wishlist(db: DbSession, user_id: int) -> list[ProductOut]:
    stmt = select(WishlistItem).where(WishlistItem.user_id == user_id).order_by(WishlistItem.id)
    return [ProductOut.model_validate(w.product) for w in db.scalars(stmt)]


def _find(db: DbSession, user_id: int, product_id: int) -> WishlistItem | None:
    return db.scalar(
        select(WishlistItem).where(
            WishlistItem.user_id == user_id, WishlistItem.product_id == product_id
        )
    )


@router.get("", response_model=list[ProductOut])
def get_wishlist(user: CustomerUser, db: DbSession) -> list[ProductOut]:
    return _wishlist(db, user.id)


@router.post("/{product_id}", response_model=list[ProductOut])
def add_to_wishlist(product_id: int, user: CustomerUser, db: DbSession) -> list[ProductOut]:
    if db.get(Product, product_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if _find(db, user.id, product_id) is None:
        db.add(WishlistItem(user_id=user.id, product_id=product_id))
        db.commit()
    return _wishlist(db, user.id)


@router.delete("/{product_id}", response_model=list[ProductOut])
def remove_from_wishlist(product_id: int, user: CustomerUser, db: DbSession) -> list[ProductOut]:
    item = _find(db, user.id, product_id)
    if item is not None:
        db.delete(item)
        db.commit()
    return _wishlist(db, user.id)
