from pydantic import BaseModel, HttpUrl


class PageRequest(BaseModel):
    url: HttpUrl
    wait_for: str | None = None


class ExtractRequest(PageRequest):
    fields: dict[str, str]


class ScreenshotRequest(PageRequest):
    full_page: bool = False


class RenderResponse(BaseModel):
    url: str
    status: int | None
    html: str


class ExtractResponse(BaseModel):
    url: str
    data: dict[str, str | None]
