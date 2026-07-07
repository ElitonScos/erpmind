"""Seed the database with demo products, orders and invoices.

Run inside the container (or with DATABASE_URL pointing at Postgres):
    python -m scripts.seed
"""
from app.database import SessionLocal, init_db
from app.schemas.order import OrderCreate, OrderLine
from app.schemas.product import ProductCreate
from app.services import inventory_service, order_service


def run() -> None:
    init_db()
    session = SessionLocal()
    try:
        catalog = [
            ProductCreate(sku="KEY-01", name="Mechanical Keyboard", unit_price=350, stock=40),
            ProductCreate(sku="MOU-01", name="Wireless Mouse", unit_price=120, stock=8),
            ProductCreate(sku="MON-27", name='27" Monitor', unit_price=1500, stock=5),
            ProductCreate(sku="USB-C", name="USB-C Hub", unit_price=90, stock=60),
        ]
        products = [inventory_service.create_product(session, p) for p in catalog]

        order_service.create_order(
            session,
            OrderCreate(
                customer="Acme Ltda",
                lines=[
                    OrderLine(product_id=products[0].id, quantity=2),
                    OrderLine(product_id=products[3].id, quantity=3),
                ],
            ),
        )
        order_service.create_order(
            session,
            OrderCreate(
                customer="Globex SA",
                lines=[OrderLine(product_id=products[2].id, quantity=1)],
            ),
        )
        print("Seed complete: products, orders and invoices created.")
    finally:
        session.close()


if __name__ == "__main__":
    run()
