from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.sql.elements import ColumnElement

from app.deps import DbSession, SellerUser
from app.models import Product, Role, User
from app.schemas import (
    ProductCreate,
    ProductListOut,
    ProductOut,
    ProductUpdate,
    UploadSignatureOut,
)
from app.services.cloudinary_service import build_upload_signature

router = APIRouter(prefix="/products", tags=["products"])


def _get_product_or_404(db: DbSession, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


def _assert_can_modify(user: User, product: Product) -> None:
    """Admin: any product. Sales person: only products they own."""
    if user.role != Role.ADMIN.value and product.seller_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You can only modify your own products"
        )


@router.get("", response_model=ProductListOut)
def list_products(
    db: DbSession,
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: Annotated[str | None, Query(max_length=100)] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    sort: Literal["newest", "price_asc", "price_desc"] = "newest",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 12,
) -> ProductListOut:
    """Public: list / search / filter products."""
    conditions: list[ColumnElement[bool]] = []
    if q:
        like = f"%{q}%"
        conditions.append(Product.name.ilike(like) | Product.description.ilike(like))
    if category:
        conditions.append(func.lower(Product.category) == category.lower())
    if min_price is not None:
        conditions.append(Product.price >= min_price)
    if max_price is not None:
        conditions.append(Product.price <= max_price)

    total = db.scalar(select(func.count(Product.id)).where(*conditions)) or 0
    sort_options: dict[str, tuple[ColumnElement[Any], ...]] = {
        "newest": (Product.created_at.desc(), Product.id.desc()),
        "price_asc": (Product.price.asc(), Product.id.asc()),
        "price_desc": (Product.price.desc(), Product.id.desc()),
    }
    order_by = sort_options[sort]
    stmt = (
        select(Product)
        .where(*conditions)
        .order_by(*order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt))
    return ProductListOut(
        items=[ProductOut.model_validate(p) for p in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/categories", response_model=list[str])
def list_categories(db: DbSession) -> list[str]:
    return list(db.scalars(select(Product.category).distinct().order_by(Product.category)))


@router.get("/manage", response_model=list[ProductOut])
def list_manageable_products(user: SellerUser, db: DbSession) -> list[Product]:
    """Admin sees every product; a sales person sees only their own."""
    stmt = select(Product).order_by(Product.id.desc())
    if user.role != Role.ADMIN.value:
        stmt = stmt.where(Product.seller_id == user.id)
    return list(db.scalars(stmt))


@router.get("/upload-signature", response_model=UploadSignatureOut)
def upload_signature(_: SellerUser) -> UploadSignatureOut:
    return build_upload_signature()


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: DbSession) -> Product:
    return _get_product_or_404(db, product_id)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, user: SellerUser, db: DbSession) -> Product:
    product = Product(**payload.model_dump(), seller_id=user.id)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.put("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int, payload: ProductUpdate, user: SellerUser, db: DbSession
) -> Product:
    product = _get_product_or_404(db, product_id)
    _assert_can_modify(user, product)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, user: SellerUser, db: DbSession) -> None:
    product = _get_product_or_404(db, product_id)
    _assert_can_modify(user, product)
    db.delete(product)
    db.commit()
