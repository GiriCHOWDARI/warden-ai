"""Request/response schemas for the REST surface. See docs/LLD.md s5."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from warden.core.models import Job

_EXAMPLE_REQUEST = {
    "source_path": "app.py",
    "language": "python",
    "content": (
        "import pickle\n\n"
        "def load_session(data):\n"
        "    return pickle.loads(data)\n"
    ),
    "requirements_txt": "django==2.0.1\nrequests==2.18.0\n",
}


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_EXAMPLE_REQUEST]})

    source_path: str = Field(
        ...,
        description="Path of the file being analyzed, as it would appear in "
        "the repo. Used only to label findings (`file`) — it doesn't need "
        "to exist anywhere; a plain filename like `app.py` is fine for a "
        "pasted snippet.",
        examples=["app.py"],
    )
    language: str = Field(
        default="python",
        description="Source language, used as a hint for the review agent's "
        "prompt and for syntax context. The static security scanner's "
        "pattern rules currently target Python.",
        examples=["python"],
    )
    content: str = Field(
        ..., description="The full source code to analyze.", min_length=1
    )
    requirements_txt: str | None = Field(
        default=None,
        description="Optional `requirements.txt` contents (one `name==version` "
        "pin per line). When present, each pin is checked against "
        "[OSV.dev](https://osv.dev) for known CVEs — omit it to skip "
        "dependency scanning entirely.",
        examples=["django==2.0.1\nrequests==2.18.0\n"],
    )


class AnalyzeResponse(BaseModel):
    job: Job = Field(
        ...,
        description="The completed job: review, test-gen, and security "
        "results, each `null` only if that agent didn't run (e.g. no "
        "`requirements_txt` means no dependency-CVE findings).",
    )
