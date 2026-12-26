"""FastAPI app: the composition root. Builds the LLMClient (Groq if
GROQ_API_KEY is set, else Fake) and the graph exactly once at startup, then
every request runs the already-compiled graph (DIP: nothing below this file
imports a concrete LLMClient or Scanner)."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from warden.api.schemas import AnalyzeRequest, AnalyzeResponse
from warden.core.models import CodeContext
from warden.graph import build_graph
from warden.llm.fake_client import FakeLLMClient

app = FastAPI(title="Warden", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _build_llm():
    if os.environ.get("GROQ_API_KEY"):
        from warden.llm.groq_client import GroqClient

        return GroqClient()
    return FakeLLMClient(fixed_response="{}")


_llm = _build_llm()
_graph = build_graph(_llm)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    job_id = str(uuid.uuid4())
    ctx = CodeContext(source_path=req.source_path, language=req.language, content=req.content)
    requirements_ctx = (
        CodeContext(source_path="requirements.txt", language="text", content=req.requirements_txt)
        if req.requirements_txt
        else None
    )
    result = _graph.invoke(
        {"job_id": job_id, "ctx": ctx, "requirements_ctx": requirements_ctx}
    )
    return AnalyzeResponse(job=result["job"])


# Serve the built frontend (frontend/dist) as static files, same-origin with
# the API above, so the deployed app is a single URL. Registered last: every
# API route above is matched first, and this mount only catches whatever
# falls through (the SPA's own assets, and "/" via html=True). If the
# frontend hasn't been built yet (local dev without `npm run build`), skip
# the mount instead of crashing the whole app on startup.
_frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")
