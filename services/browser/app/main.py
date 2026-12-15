import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from app.browser import BrowserPool, NavigationError, WaitTimeout
from app.schemas import ExtractRequest, ExtractResponse, PageRequest, RenderResponse, ScreenshotRequest


async def text_of(page, selector: str) -> str | None:
    element = await page.query_selector(selector)
    if element is None:
        return None
    return (await element.inner_text()).strip()


def create_app(pool) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await pool.start()
        yield
        await pool.stop()

    app = FastAPI(title="Browser", lifespan=lifespan)

    @app.exception_handler(NavigationError)
    async def navigation_failed(request: Request, error: NavigationError):
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @app.exception_handler(WaitTimeout)
    async def wait_timed_out(request: Request, error: WaitTimeout):
        return JSONResponse(status_code=504, content={"detail": str(error)})

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.post("/render", response_model=RenderResponse)
    async def render(body: PageRequest):
        url = str(body.url)
        async with pool.open(url, body.wait_for) as (page, status):
            return RenderResponse(url=url, status=status, html=await page.content())

    @app.post("/extract", response_model=ExtractResponse)
    async def extract(body: ExtractRequest):
        url = str(body.url)
        async with pool.open(url, body.wait_for) as (page, _):
            texts = await asyncio.gather(*(text_of(page, selector) for selector in body.fields.values()))
        return ExtractResponse(url=url, data=dict(zip(body.fields, texts)))

    @app.post("/screenshot")
    async def screenshot(body: ScreenshotRequest):
        async with pool.open(str(body.url), body.wait_for) as (page, _):
            image = await page.screenshot(full_page=body.full_page)
        return Response(content=image, media_type="image/png")

    return app


app = create_app(
    BrowserPool(
        max_pages=int(os.getenv("MAX_CONCURRENT_PAGES", "4")),
        timeout_ms=int(os.getenv("PAGE_TIMEOUT_MS", "15000")),
    )
)
