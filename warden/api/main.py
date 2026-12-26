"""FastAPI app: the composition root. Builds the LLMClient (Groq if
GROQ_API_KEY is set, else Fake) and the graph exactly once at startup, then
every request runs the already-compiled graph (DIP: nothing below this file
imports a concrete LLMClient or Scanner)."""
from __future__ import annotations

import os
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
