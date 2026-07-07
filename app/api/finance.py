from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas.invoice import InvoiceOut
from app.services import finance_service

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(status: str | None = None, session: Session = Depends(get_session)):
    return finance_service.list_invoices(session, status=status)


@router.post("/invoices/{invoice_id}/pay", response_model=InvoiceOut)
def pay_invoice(invoice_id: int, session: Session = Depends(get_session)):
    return finance_service.mark_paid(session, invoice_id)


@router.get("/receivables")
def receivables(session: Session = Depends(get_session)):
    return {"open_receivables": finance_service.receivables_total(session)}
