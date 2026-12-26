"""Request/response schemas for the REST surface. See docs/LLD.md s5."""
from __future__ import annotations

from pydantic import BaseModel

from warden.core.models import Job


class AnalyzeRequest(BaseModel):
    source_path: str
    language: str = "python"
    content: str
    requirements_txt: str | None = None  # optional, enables dependency CVE scanning


class AnalyzeResponse(BaseModel):
    job: Job
