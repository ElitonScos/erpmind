"""Tests for the deterministic AI agent path (offline mode)."""
from app.ai.agent import Agent
from app.schemas.order import OrderCreate, OrderLine
from app.schemas.product import ProductCreate
from app.services import inventory_service, order_service


def _setup(session):
    inventory_service.create_product(
        session, ProductCreate(sku="LOW-1", name="Cable", unit_price=10, stock=3)
    )
    p = inventory_service.create_product(
        session, ProductCreate(sku="OK-1", name="Dock", unit_price=100, stock=50)
    )
    order_service.create_order(
        session,
        OrderCreate(customer="Acme", lines=[OrderLine(product_id=p.id, quantity=2)]),
    )


def test_agent_answers_low_stock(session):
    _setup(session)
    resp = Agent().ask(session, "Which products are low on stock and need reorder?")
    assert resp.mode == "deterministic"
    assert resp.actions and resp.actions[0]["tool"] == "low_stock"
    assert "LOW-1" in resp.answer


def test_agent_answers_receivables(session):
    _setup(session)
    resp = Agent().ask(session, "What is our open receivables total?")
    assert resp.actions[0]["tool"] == "receivables_total"
    assert "200.00" in resp.answer


def test_agent_grounds_policy_question_with_rag(session):
    _setup(session)
    resp = Agent().ask(session, "What is the shipping policy for orders?")
    # Retrieved knowledge mentions that only confirmed orders can ship.
    assert "confirmed" in resp.answer.lower()
