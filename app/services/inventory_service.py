"""Inventory module business logic."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.exceptions import NotFoundError
from app.models.product import Product
from app.schemas.product import ProductCreate


def create_product(session: Session, data: ProductCreate) -> Product:
    product = Product(
        sku=data.sku, name=data.name, unit_price=data.unit_price, stock=data.stock
    )
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


def list_products(session: Session) -> list[Product]:
    return list(session.scalars(select(Product).order_by(Product.sku)))


def get_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if product is None:
        raise NotFoundError(f"Product {product_id} not found")
    return product


def low_stock(session: Session, threshold: int = 10) -> list[Product]:
    """Products at or below the reorder threshold - used by the AI agent."""
    stmt = select(Product).where(Product.stock <= threshold).order_by(Product.stock)
    return list(session.scalars(stmt))


def adjust_stock(session: Session, product_id: int, delta: int) -> Product:
    product = get_product(session, product_id)
    product.stock = max(0, product.stock + delta)
    session.commit()
    session.refresh(product)
    return product
