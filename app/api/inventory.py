from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_session
from app.schemas.product import ProductCreate, ProductOut
from app.services import inventory_service

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductCreate, session: Session = Depends(get_session)):
    return inventory_service.create_product(session, data)


@router.get("/products", response_model=list[ProductOut])
def list_products(session: Session = Depends(get_session)):
    return inventory_service.list_products(session)


@router.get("/products/low-stock", response_model=list[ProductOut])
def low_stock(threshold: int = 10, session: Session = Depends(get_session)):
    return inventory_service.low_stock(session, threshold=threshold)
