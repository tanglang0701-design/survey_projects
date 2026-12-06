from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ExportLinkIn(BaseModel):
    format: Literal["csv", "xlsx"] = "csv"
    model_config = ConfigDict(extra="forbid")


class ExportLinkOut(BaseModel):
    url: str
    expires_at: datetime
