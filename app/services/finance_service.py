"""Finance module business logic (accounts receivable)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.exceptions import InvalidTransitionError, NotFoundError
from app.models.invoice import Invoice


def create_invoice(session: Session, order_id: int, amount: float) -> Invoice:
    invoice = Invoice(order_id=order_id, amount=amount, status="open")
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return invoice


def list_invoices(session: Session, status: str | None = None) -> list[Invoice]:
    stmt = select(Invoice)
    if status:
        stmt = stmt.where(Invoice.status == status)
    return list(session.scalars(stmt.order_by(Invoice.id)))


def mark_paid(session: Session, invoice_id: int) -> Invoice:
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise NotFoundError(f"Invoice {invoice_id} not found")
    if invoice.status == "paid":
        raise InvalidTransitionError("Invoice already paid")
    invoice.status = "paid"
    session.commit()
    session.refresh(invoice)
    return invoice


def receivables_total(session: Session) -> float:
    """Sum of all open (unpaid) invoices - a common ERP/AI question."""
    open_invoices = list_invoices(session, status="open")
    return float(sum(inv.amount for inv in open_invoices))
