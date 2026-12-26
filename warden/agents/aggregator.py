"""Merges the three parallel subgraph outputs (review, tests, security) into
one Job result. SRP: this is the only place that assembles a final Job."""
from __future__ import annotations

from warden.core.models import Job, ReviewResult, SecurityReport, TestSuiteResult


def aggregate(
    job_id: str,
    review: ReviewResult,
    tests: TestSuiteResult,
    security: SecurityReport,
) -> Job:
    return Job(
        id=job_id,
        status="done",
        review=review,
        tests=tests,
        security=security,
    )
