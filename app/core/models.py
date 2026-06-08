from datetime import datetime

from pydantic import BaseModel, HttpUrl


class URLCreate(BaseModel):
    original_url: HttpUrl


class URLResponse(BaseModel):
    id: str
    original_url: str
    short_key: str
    hits: int
    created_at: datetime
