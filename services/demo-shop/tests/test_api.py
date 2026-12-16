import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app(size=30, price_change_minutes=5))


def test_list_products(client):
    response = client.get("/api/products", params={"page": 2, "per_page": 10})

    body = response.json()
    assert response.status_code == 200
    assert body["total"] == 30
    assert [p["id"] for p in body["products"]] == list(range(11, 21))


def test_get_product(client):
    response = client.get("/api/products/5")

    assert response.status_code == 200
    assert set(response.json()) == {"id", "name", "category", "price", "in_stock"}


def test_unknown_product_is_404(client):
    assert client.get("/api/products/31").status_code == 404
    assert client.get("/products/31").status_code == 404


def test_product_page_is_an_empty_shell(client):
    name = client.get("/api/products/5").json()["name"]
    html = client.get("/products/5").text

    assert 'class="product-name' in html
    assert name not in html


def test_static_files_are_revalidated(client):
    # Cloudflare otherwise caches shop.js for hours and serves it with a newer page.
    response = client.get("/static/shop.js")

    assert response.headers["cache-control"] == "no-cache"


def test_sitemap_lists_every_product(client):
    response = client.get("/sitemap.xml")

    assert response.headers["content-type"].startswith("application/xml")
    assert response.text.count("<loc>") == 30
    assert "http://testserver/products/30</loc>" in response.text
