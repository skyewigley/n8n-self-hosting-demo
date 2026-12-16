import os
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.catalog import Catalog

STATIC_DIR = Path(__file__).parent / "static"


def create_app(size: int, price_change_minutes: int) -> FastAPI:
    catalog = Catalog(size=size, price_change_minutes=price_change_minutes)
    app = FastAPI(title="Demo Shop")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.middleware("http")
    async def revalidate_static_files(request: Request, call_next):
        # Without this, Cloudflare caches shop.js for hours and pairs it with newer HTML.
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
        return FileResponse(STATIC_DIR / "products.html")

    @app.get("/products/{product_id}")
    def product_page(product_id: int):
        find_product(product_id)
        return FileResponse(STATIC_DIR / "product.html")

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
