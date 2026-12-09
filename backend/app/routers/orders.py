from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.deps import AdminUser, CustomerUser, DbSession, SalesUser
from app.models import Order, OrderItem, OrderStatus, Product, User
from app.schemas import OrderOut, OrderStats, OrderStatusUpdate
from app.services.orders import order_to_out

router = APIRouter(prefix="/orders", tags=["orders"])

_NEWEST_FIRST = (Order.created_at.desc(), Order.id.desc())
_VISIBLE = Order.status != OrderStatus.PENDING_PAYMENT.value  # unpaid checkouts are hidden


@router.get("/my", response_model=list[OrderOut])
def my_orders(user: CustomerUser, db: DbSession) -> list[OrderOut]:
    stmt = select(Order).where(Order.user_id == user.id, _VISIBLE).order_by(*_NEWEST_FIRST)
    return [order_to_out(o) for o in db.scalars(stmt)]


@router.get("/seller", response_model=list[OrderOut])
def seller_orders(user: SalesUser, db: DbSession) -> list[OrderOut]:
    """Orders containing the sales person's products - showing only their own line items."""
    mine = select(OrderItem.order_id).where(OrderItem.seller_id == user.id)
    stmt = select(Order).where(_VISIBLE, Order.id.in_(mine)).order_by(*_NEWEST_FIRST)
    return [order_to_out(o, seller_id=user.id, include_customer=True) for o in db.scalars(stmt)]


@router.get("/stats", response_model=OrderStats)
def order_stats(_: AdminUser, db: DbSession) -> OrderStats:
    revenue_statuses = [
        s.value
        for s in OrderStatus
        if s not in (OrderStatus.PENDING_PAYMENT, OrderStatus.CANCELLED)
    ]
    total_sales = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.status.in_(revenue_statuses)
        )
    )
    by_status = db.execute(
        select(Order.status, func.count(Order.id)).where(_VISIBLE).group_by(Order.status)
    ).all()
    return OrderStats(
        total_sales=float(total_sales or 0),
        total_orders=sum(count for _, count in by_status),
        total_users=db.scalar(select(func.count(User.id))) or 0,
        total_products=db.scalar(select(func.count(Product.id))) or 0,
        orders_by_status={status_: count for status_, count in by_status},
    )


@router.get("", response_model=list[OrderOut])
def all_orders(
    _: AdminUser,
    db: DbSession,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
) -> list[OrderOut]:
    stmt = select(Order).where(_VISIBLE).order_by(*_NEWEST_FIRST)
    if status_filter:
        stmt = stmt.where(Order.status == status_filter)
    return [order_to_out(o, include_customer=True) for o in db.scalars(stmt)]


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: int, payload: OrderStatusUpdate, _: AdminUser, db: DbSession
) -> OrderOut:
    order = db.get(Order, order_id)
    if order is None or order.status == OrderStatus.PENDING_PAYMENT.value:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    order.status = payload.status
    db.commit()
    db.refresh(order)
    return order_to_out(order, include_customer=True)
