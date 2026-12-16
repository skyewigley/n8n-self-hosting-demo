import hashlib
import os
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from app.catalog import Catalog

STATIC_DIR = Path(__file__).parent / "static"


def load_page(name: str) -> str:
    """Stamp the script URL with a hash of shop.js, so a changed script gets a new URL.

    Cloudflare tells browsers to cache static files for hours whatever the origin
    says; a new URL is the only thing that makes them fetch the new script.
    """
    version = hashlib.sha256((STATIC_DIR / "shop.js").read_bytes()).hexdigest()[:12]
    return (STATIC_DIR / name).read_text(encoding="utf-8").replace("{shop_js_version}", version)


def create_app(size: int, price_change_minutes: int) -> FastAPI:
    catalog = Catalog(size=size, price_change_minutes=price_change_minutes)
    products_html = load_page("products.html")
    product_html = load_page("product.html")
    app = FastAPI(title="Demo Shop")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.middleware("http")
    async def revalidate_static_files(request: Request, call_next):
        # Makes Cloudflare's edge check the origin for a newer file on every request.
        response = await call_next(request)
        if request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    def find_product(product_id: int):
        product = catalog.get(product_id, datetime.now(timezone.utc))
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return product

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/products")
    def list_products(page: int = Query(1, ge=1), per_page: int = Query(24, ge=1, le=100)):
        products = catalog.page(page, per_page, datetime.now(timezone.utc))
        return {
            "page": page,
            "per_page": per_page,
            "total": catalog.size,
            "products": [asdict(product) for product in products],
        }

    @app.get("/api/products/{product_id}")
    def get_product(product_id: int):
        return asdict(find_product(product_id))

    @app.get("/")
    @app.get("/products")
    def products_page():
        return HTMLResponse(products_html)

    @app.get("/products/{product_id}")
    def product_page(product_id: int):
        find_product(product_id)
        return HTMLResponse(product_html)

    @app.get("/sitemap.xml")
    def sitemap(request: Request):
        base_url = str(request.base_url).rstrip("/")
        urls = "".join(
            f"<url><loc>{base_url}/products/{product_id}</loc></url>"
            for product_id in range(1, catalog.size + 1)
        )
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
        )
        return Response(content=xml, media_type="application/xml")

    return app


app = create_app(
    size=int(os.getenv("PRODUCT_COUNT", "5000")),
    price_change_minutes=int(os.getenv("PRICE_CHANGE_MINUTES", "5")),
)
