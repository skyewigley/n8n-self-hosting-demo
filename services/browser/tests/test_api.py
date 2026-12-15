from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient

from app.browser import NavigationError, WaitTimeout
from app.main import create_app

URL = "http://demo-shop:8000/products/1"


class FakeElement:
    def __init__(self, text):
        self.text = text

    async def inner_text(self):
        return self.text


class FakePage:
    def __init__(self, elements):
        self.elements = elements

    async def content(self):
        return "<html><h1>Rendered</h1></html>"

    async def query_selector(self, selector):
        text = self.elements.get(selector)
        return FakeElement(text) if text is not None else None

    async def screenshot(self, full_page):
        return b"\x89PNG fake"


class FakePool:
    def __init__(self, elements=None, error=None):
        self.elements = elements or {}
        self.error = error
        self.opened = []

    async def start(self):
        pass

    async def stop(self):
        pass

    @asynccontextmanager
    async def open(self, url, wait_for=None):
        self.opened.append((url, wait_for))
        if self.error:
            raise self.error
        yield FakePage(self.elements), 200


def client_for(pool):
    return TestClient(create_app(pool))


def test_health():
    with client_for(FakePool()) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_render_returns_the_rendered_html():
    with client_for(FakePool()) as client:
        response = client.post("/render", json={"url": URL})

    assert response.json() == {"url": URL, "status": 200, "html": "<html><h1>Rendered</h1></html>"}


def test_extract_returns_text_per_field_and_null_when_missing():
    pool = FakePool(elements={"h1.product-name": "  Arlo Monitor Pro 3 \n", ".product-price": "€249.99"})

    with client_for(pool) as client:
        response = client.post("/extract", json={
            "url": URL,
            "wait_for": "h1.product-name:not(:empty)",
            "fields": {"name": "h1.product-name", "price": ".product-price", "rating": ".rating"},
        })

    assert response.json() == {
        "url": URL,
        "data": {"name": "Arlo Monitor Pro 3", "price": "€249.99", "rating": None},
    }
    assert pool.opened == [(URL, "h1.product-name:not(:empty)")]


def test_screenshot_returns_png():
    with client_for(FakePool()) as client:
        response = client.post("/screenshot", json={"url": URL})

    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_unreachable_page_is_502():
    pool = FakePool(error=NavigationError("net::ERR_NAME_NOT_RESOLVED"))

    with client_for(pool) as client:
        response = client.post("/render", json={"url": URL})

    assert response.status_code == 502
    assert "ERR_NAME_NOT_RESOLVED" in response.json()["detail"]


def test_wait_timeout_is_504():
    pool = FakePool(error=WaitTimeout("Timed out waiting for .never"))

    with client_for(pool) as client:
        response = client.post("/extract", json={"url": URL, "wait_for": ".never", "fields": {"x": ".x"}})

    assert response.status_code == 504


@pytest.mark.parametrize("url", ["not a url", "ftp://example.com"])
def test_invalid_url_is_422(url):
    with client_for(FakePool()) as client:
        assert client.post("/render", json={"url": url}).status_code == 422
