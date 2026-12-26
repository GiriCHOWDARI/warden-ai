"""Pydantic data models shared across the pipeline. See docs/LLD.md s3."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel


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
    id: str
    category: str  # "security" | "review" | "test"
    rule_id: str
    severity: Severity
    message: str
    file: str
    line: int | None = None
    suggested_fix: str | None = None


class ReviewResult(BaseModel):
    summary: str
    findings: list[Finding]


class TestSuiteResult(BaseModel):
    generated_code: str
    tests_total: int
    tests_passed: int
    tests_failed: int
    pass_rate: float


class SecurityReport(BaseModel):
    findings: list[Finding]
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int


class Job(BaseModel):
    id: str
    status: str  # "queued" | "running" | "done" | "failed"
    review: ReviewResult | None = None
    tests: TestSuiteResult | None = None
    security: SecurityReport | None = None
    error: str | None = None


class ProgressEvent(BaseModel):
    agent: str
    status: str  # "started" | "done" | "failed"
    message: str
