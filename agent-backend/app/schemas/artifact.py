from datetime import datetime

from pydantic import BaseModel


class ArtifactOut(BaseModel):
    id: str
    name: str
    content_type: str
    size: int
    survey_id: int | None = None
    storage: str
    created_at: datetime
    expires_at: datetime


class ArtifactListOut(BaseModel):
    items: list[ArtifactOut]
    total: int


class DownloadTokenOut(BaseModel):
    token: str
    url: str
    expires_at: datetime
