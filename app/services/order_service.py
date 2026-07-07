"""Sales module business logic.

Order creation is the module that ties the ERP together: it validates
inventory, decrements stock, computes totals and automatically raises an
invoice in the finance module - the kind of cross-module workflow the AI
agent orchestrates through tools.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.exceptions import (
    InsufficientStockError,
    InvalidTransitionError,
    NotFoundError,
)
from app.models.order import Order, OrderItem
from app.models.product import Product
from app.schemas.order import OrderCreate
from app.services import finance_service

_TRANSITIONS = {
    "queued": {"confirmed", "cancelled"},
    "confirmed": {"shipped", "cancelled"},
    "shipped": set(),
    "cancelled": set(),
}


def create_order(session: Session, data: OrderCreate) -> Order:
    order = Order(customer=data.customer, status="queued", total=0)
    total = 0.0

    for line in data.lines:
        product = session.get(Product, line.product_id)
        if product is None:
            raise NotFoundError(f"Product {line.product_id} not found")
        if product.stock < line.quantity:
            raise InsufficientStockError(
                f"Product {product.sku} has {product.stock} in stock, "
                f"{line.quantity} requested"
            )
        product.stock -= line.quantity
        unit_price = float(product.unit_price)
        total += unit_price * line.quantity
        order.items.append(
            OrderItem(
                product_id=product.id,
                quantity=line.quantity,
                unit_price=unit_price,
            )
        )

    order.total = total
    session.add(order)
    session.flush()  # assign order.id before invoicing

    finance_service.create_invoice(session, order_id=order.id, amount=total)

    session.commit()
    session.refresh(order)
    return order


def list_orders(session: Session, status: str | None = None) -> list[Order]:
    stmt = select(Order)
    if status:
        stmt = stmt.where(Order.status == status)
    return list(session.scalars(stmt.order_by(Order.id)))


def get_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return order


def set_status(session: Session, order_id: int, new_status: str) -> Order:
    order = get_order(session, order_id)
    if new_status not in _TRANSITIONS.get(order.status, set()):
        raise InvalidTransitionError(
            f"Cannot move order {order_id} from {order.status} to {new_status}"
        )
    order.status = new_status
    session.commit()
    session.refresh(order)
    return order
