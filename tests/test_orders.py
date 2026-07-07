"""Business-rule tests for the sales/inventory/finance integration."""
import pytest

from app.domain.exceptions import InsufficientStockError, InvalidTransitionError
from app.schemas.order import OrderCreate, OrderLine
from app.schemas.product import ProductCreate
from app.services import finance_service, inventory_service, order_service


def _product(session, sku="P-1", price=100, stock=10):
    return inventory_service.create_product(
        session, ProductCreate(sku=sku, name="Widget", unit_price=price, stock=stock)
    )


def test_create_order_decrements_stock_and_raises_invoice(session):
    product = _product(session, stock=10, price=50)

    order = order_service.create_order(
        session,
        OrderCreate(customer="Acme", lines=[OrderLine(product_id=product.id, quantity=3)]),
    )

    assert order.status == "queued"
    assert float(order.total) == 150.0
    assert inventory_service.get_product(session, product.id).stock == 7

    invoices = finance_service.list_invoices(session)
    assert len(invoices) == 1
    assert float(invoices[0].amount) == 150.0
    assert finance_service.receivables_total(session) == 150.0


def test_insufficient_stock_is_rejected(session):
    product = _product(session, stock=1)
    with pytest.raises(InsufficientStockError):
        order_service.create_order(
            session,
            OrderCreate(
                customer="Acme", lines=[OrderLine(product_id=product.id, quantity=5)]
            ),
        )


def test_invalid_status_transition_is_blocked(session):
    product = _product(session, stock=5)
    order = order_service.create_order(
        session,
        OrderCreate(customer="Acme", lines=[OrderLine(product_id=product.id, quantity=1)]),
    )
    # queued -> shipped is not allowed; must confirm first.
    with pytest.raises(InvalidTransitionError):
        order_service.set_status(session, order.id, "shipped")

    order_service.set_status(session, order.id, "confirmed")
    shipped = order_service.set_status(session, order.id, "shipped")
    assert shipped.status == "shipped"


def test_paying_invoice_reduces_receivables(session):
    product = _product(session, stock=5, price=200)
    order_service.create_order(
        session,
        OrderCreate(customer="Acme", lines=[OrderLine(product_id=product.id, quantity=1)]),
    )
    invoice = finance_service.list_invoices(session, status="open")[0]
    finance_service.mark_paid(session, invoice.id)
    assert finance_service.receivables_total(session) == 0.0
