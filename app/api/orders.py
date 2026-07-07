from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas.order import OrderCreate, OrderOut
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


class StatusUpdate(BaseModel):
    status: str


@router.post("", response_model=OrderOut, status_code=201)
def create_order(data: OrderCreate, session: Session = Depends(get_session)):
    return order_service.create_order(session, data)


@router.get("", response_model=list[OrderOut])
def list_orders(status: str | None = None, session: Session = Depends(get_session)):
    return order_service.list_orders(session, status=status)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, session: Session = Depends(get_session)):
    return order_service.get_order(session, order_id)


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_status(
    order_id: int, body: StatusUpdate, session: Session = Depends(get_session)
):
    return order_service.set_status(session, order_id, body.status)
