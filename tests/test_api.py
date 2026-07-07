"""End-to-end API tests via FastAPI's TestClient."""


def _create_product(client, sku="API-1", price=100, stock=10):
    resp = client.post(
        "/inventory/products",
        json={"sku": sku, "name": "Thing", "unit_price": price, "stock": stock},
    )
    assert resp.status_code == 201
    return resp.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_order_lifecycle_over_http(client):
    product = _create_product(client, stock=5, price=80)

    created = client.post(
        "/orders",
        json={"customer": "Acme", "lines": [{"product_id": product["id"], "quantity": 2}]},
    )
    assert created.status_code == 201
    order = created.json()
    assert order["total"] == 160.0

    # queued -> shipped is rejected
    bad = client.patch(f"/orders/{order['id']}/status", json={"status": "shipped"})
    assert bad.status_code == 409

    ok = client.patch(f"/orders/{order['id']}/status", json={"status": "confirmed"})
    assert ok.status_code == 200

    receivables = client.get("/finance/receivables").json()
    assert receivables["open_receivables"] == 160.0


def test_insufficient_stock_returns_409(client):
    product = _create_product(client, stock=1)
    resp = client.post(
        "/orders",
        json={"customer": "Acme", "lines": [{"product_id": product["id"], "quantity": 9}]},
    )
    assert resp.status_code == 409


def test_ai_ask_endpoint(client):
    _create_product(client, sku="LS-1", stock=2)
    resp = client.post("/ai/ask", json={"question": "any products low on stock?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "deterministic"
    assert body["actions"][0]["tool"] == "low_stock"
