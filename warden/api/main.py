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
from scalar_fastapi import Layout, Theme, get_scalar_api_reference

from warden.api.schemas import AnalyzeRequest, AnalyzeResponse
from warden.core.models import CodeContext
from warden.graph import build_graph
from warden.llm.fake_client import FakeLLMClient

_DESCRIPTION = """
Warden runs a pasted source file through three agents in parallel — code
review, test generation, and security scanning — and merges the results
into one severity-ranked report.

**Security scanning** combines a static pattern scanner (hardcoded
secrets, dangerous `eval`/`exec`, unsafe deserialization, …) with live
[OSV.dev](https://osv.dev) dependency-CVE lookups against an optional
`requirements.txt`, then an LLM triage pass merges and re-scores both
sources.

**Code review** is an LLM pass over the submitted file for bugs, unclear
naming, missing error handling, and maintainability issues — kept
separate from security findings so each report stays legible.

There's no auth and no rate limiting here — this is a showcase deployment,
not a production multi-tenant service. Don't submit anything you wouldn't
want in a public demo's logs.
"""

app = FastAPI(
    title="Warden API",
    summary="Agentic code review, test generation & security scanning.",
    description=_DESCRIPTION,
    version="0.1.0",
    contact={
        "name": "Warden on GitHub",
        "url": "https://github.com/GiriCHOWDARI/warden-ai",
    },
    license_info={"name": "MIT", "url": "https://github.com/GiriCHOWDARI/warden-ai/blob/main/LICENSE"},
    openapi_tags=[
        {
            "name": "analysis",
            "description": "Submit code and get back review, test-gen, and security results.",
        },
        {"name": "ops", "description": "Liveness and operational endpoints."},
    ],
    docs_url=None,  # replaced below with Scalar, a more readable reference UI
)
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


@app.get(
    "/healthz",
    tags=["ops"],
    summary="Liveness check",
    description="Returns 200 once the app has finished building its LLM "
    "client and LangGraph pipeline at startup. Used by Catalyst AppSail "
    "to confirm the instance is ready to serve traffic.",
)
def healthz():
    return {"status": "ok"}


@app.post(
    "/api/analyze",
    response_model=AnalyzeResponse,
    tags=["analysis"],
    summary="Analyze a source file",
    description="Runs the review, test-generation, and security-scanning "
    "agents over one source file and returns a merged, severity-ranked "
    "report. Each agent degrades independently on failure (an LLM error "
    "or OSV.dev timeout never fails the whole job) rather than crashing "
    "the request, so a partial report is still a valid `200`.",
)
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


@app.get("/docs", include_in_schema=False)
def api_reference():
    """Scalar's API reference UI: a more legible alternative to the default
    Swagger UI, generated from the same OpenAPI schema above (no separate
    source of truth to keep in sync)."""
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title=app.title,
        layout=Layout.MODERN,
        theme=Theme.PURPLE,  # matches the dashboard's violet accent
        dark_mode=True,
        scalar_favicon_url="/favicon.svg",
        default_open_all_tags=True,
        telemetry=False,
    )


# Serve the built frontend (frontend/dist) as static files, same-origin with
# the API above, so the deployed app is a single URL. Registered last: every
# API route above is matched first, and this mount only catches whatever
# falls through (the SPA's own assets, and "/" via html=True). If the
# frontend hasn't been built yet (local dev without `npm run build`), skip
# the mount instead of crashing the whole app on startup.
_frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")
