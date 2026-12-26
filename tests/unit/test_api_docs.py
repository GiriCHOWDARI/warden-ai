"""The API's OpenAPI metadata and the Scalar reference docs at /docs. Covers
the new business logic in main.py: enriched tags/descriptions actually land
in the schema, and the Scalar route (replacing the default Swagger UI)
serves without crashing. The FastAPI app builds its LLM client at import
time, so GROQ_API_KEY must be unset before the first import to force the
fast, network-free FakeLLMClient path."""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    import importlib

    import warden.api.main as main_module

    importlib.reload(main_module)
    return TestClient(main_module.app)


def test_docs_serves_scalar_reference(client: TestClient):
    res = client.get("/docs")
    assert res.status_code == 200
    assert "scalar" in res.text.lower()
    assert "swagger" not in res.text.lower()


def test_openapi_schema_has_rich_metadata(client: TestClient):
    schema = client.get("/openapi.json").json()

    assert schema["info"]["title"] == "Warden API"
    assert len(schema["info"]["description"]) > 100
    assert {t["name"] for t in schema["tags"]} == {"analysis", "ops"}

    analyze_op = schema["paths"]["/api/analyze"]["post"]
    assert analyze_op["tags"] == ["analysis"]
    assert len(analyze_op["description"]) > 20

    request_schema = schema["components"]["schemas"]["AnalyzeRequest"]
    assert "description" in request_schema["properties"]["requirements_txt"]


def test_healthz_still_works_after_doc_changes(client: TestClient):
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
