"""One shared Chromium instance, with a limit on how many pages are open at once.

Launching a browser is slow, so it starts once with the service. Each request
gets its own context (fresh cookies and storage) that is always closed after.
The semaphore makes extra requests wait their turn instead of opening dozens of
tabs and running the container out of memory.
"""

import asyncio
from contextlib import asynccontextmanager

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeout
from playwright.async_api import async_playwright


def first_line(message: str) -> str:
    """Playwright appends a multi-line call log; the first line is the useful part."""
    return message.splitlines()[0]


class NavigationError(Exception):
    pass


class WaitTimeout(Exception):
    pass


class BrowserPool:
    def __init__(self, max_pages: int, timeout_ms: int):
        self.timeout_ms = timeout_ms
        self._slots = asyncio.Semaphore(max_pages)
        self._playwright = None
        self._browser = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch()

    async def stop(self):
        await self._browser.close()
        await self._playwright.stop()

    @asynccontextmanager
    async def open(self, url: str, wait_for: str | None = None):
        async with self._slots:
            context = await self._browser.new_context()
            try:
                page = await context.new_page()
                page.set_default_timeout(self.timeout_ms)
                status = await self._load(page, url, wait_for)
                yield page, status
            finally:
                await context.close()

    async def _load(self, page, url: str, wait_for: str | None) -> int | None:
        try:
            response = await page.goto(url, wait_until="load")
            if wait_for:
                await page.wait_for_selector(wait_for)
            else:
                await page.wait_for_load_state("networkidle")
        except PlaywrightTimeout as error:
            raise WaitTimeout(first_line(error.message)) from error
        except PlaywrightError as error:
            raise NavigationError(first_line(error.message)) from error

        return response.status if response else None
