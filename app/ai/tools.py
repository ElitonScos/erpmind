"""ERP tools exposed to the AI agent.

Each tool is a thin, audited wrapper over a domain service. The same registry
is consumed two ways:

* when an LLM is configured, the tools are bound to the model for
  function/tool calling;
* offline, a deterministic router picks a tool from the user's intent.

Keeping a single source of truth avoids drift between the two execution paths.
"""
from dataclasses import dataclass
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.services import finance_service, inventory_service, order_service


def _low_stock(session: Session, threshold: int = 10) -> dict[str, Any]:
    items = inventory_service.low_stock(session, threshold=threshold)
    return {
        "threshold": threshold,
        "products": [{"sku": p.sku, "name": p.name, "stock": p.stock} for p in items],
    }


def _receivables_total(session: Session) -> dict[str, Any]:
    return {"open_receivables": finance_service.receivables_total(session)}


def _list_orders(session: Session, status: str | None = None) -> dict[str, Any]:
    orders = order_service.list_orders(session, status=status)
    return {
        "count": len(orders),
        "orders": [
            {"id": o.id, "customer": o.customer, "status": o.status, "total": float(o.total)}
            for o in orders
        ],
    }


def _open_invoices(session: Session) -> dict[str, Any]:
    invoices = finance_service.list_invoices(session, status="open")
    return {
        "count": len(invoices),
        "invoices": [
            {"id": i.id, "order_id": i.order_id, "amount": float(i.amount)}
            for i in invoices
        ],
    }


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    func: Callable[..., dict[str, Any]]
    # JSON-schema style parameter spec, reused for LLM tool binding.
    parameters: dict[str, Any]


TOOLS: list[Tool] = [
    Tool(
        name="low_stock",
        description="List products at or below a stock threshold (reorder alert).",
        func=_low_stock,
        parameters={
            "type": "object",
            "properties": {"threshold": {"type": "integer", "default": 10}},
        },
    ),
    Tool(
        name="receivables_total",
        description="Total value of open (unpaid) invoices - accounts receivable.",
        func=_receivables_total,
        parameters={"type": "object", "properties": {}},
    ),
    Tool(
        name="list_orders",
        description="List orders, optionally filtered by status "
        "(queued, confirmed, shipped, cancelled).",
        func=_list_orders,
        parameters={
            "type": "object",
            "properties": {"status": {"type": "string"}},
        },
    ),
    Tool(
        name="open_invoices",
        description="List all open invoices awaiting payment.",
        func=_open_invoices,
        parameters={"type": "object", "properties": {}},
    ),
]

TOOLS_BY_NAME = {t.name: t for t in TOOLS}
