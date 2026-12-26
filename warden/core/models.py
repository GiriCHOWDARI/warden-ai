"""Pydantic data models shared across the pipeline. See docs/LLD.md s3."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class CodeContext(BaseModel):
    """The parsed input a given job's agents operate on."""

    source_path: str
    language: str
    content: str


class Finding(BaseModel):
    """One issue surfaced by a scanner or the review agent. `category`
    distinguishes a security finding (static scanner or dependency CVE)
    from a review finding (LLM code-quality feedback) — both share this
    shape so a client can render them with one component."""

    id: str = Field(description="Random UUID, unique within the job.")
    category: str = Field(description='One of "security", "review" or "test".')
    rule_id: str = Field(
        description='A static-scanner rule name (e.g. "hardcoded-secret"), an '
        'OSV.dev vulnerability ID (e.g. "GHSA-…"), or "llm-review" for an '
        "LLM-sourced finding."
    )
    severity: Severity
    message: str = Field(description="Human-readable description of the issue.")
    file: str = Field(description="The source_path (or requirements.txt) this finding is about.")
    line: int | None = Field(
        default=None, description="1-indexed line number, when known. Dependency-CVE findings have none."
    )
    suggested_fix: str | None = Field(
        default=None, description="A one-line remediation suggestion, when the scanner has one."
    )


class ReviewResult(BaseModel):
    """Output of the LLM code-review agent (correctness, naming,
    maintainability — explicitly not security; see SecurityReport)."""

    summary: str = Field(description="A 2-3 sentence overview of the review.")
    findings: list[Finding] = Field(description='Findings with category="review".')


class TestSuiteResult(BaseModel):
    """Output of the test-generation agent: pytest tests written for the
    submitted file, executed in a sandbox, with pass/fail counts."""

    generated_code: str = Field(description="The generated pytest source, as a string.")
    tests_total: int
    tests_passed: int
    tests_failed: int
    pass_rate: float = Field(description="tests_passed / tests_total, in [0, 1].")


class SecurityReport(BaseModel):
    """Merged output of the static pattern scanner and the OSV.dev
    dependency-CVE scanner, after the security triage agent dedupes and
    re-scores severity across both sources."""

    findings: list[Finding] = Field(description='Findings with category="security".')
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int


class Job(BaseModel):
    id: str = Field(description="Random UUID identifying this analysis run.")
    status: str = Field(description='One of "queued", "running", "done" or "failed".')
    review: ReviewResult | None = None
    tests: TestSuiteResult | None = None
    security: SecurityReport | None = None
    error: str | None = Field(
        default=None, description='Set only when status="failed".'
    )


class ProgressEvent(BaseModel):
    agent: str
    status: str  # "started" | "done" | "failed"
    message: str
