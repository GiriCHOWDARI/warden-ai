"""Core abstractions. Every agent and the orchestrator depend on these, never
on a concrete implementation (Dependency Inversion) — see docs/LLD.md s2."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import CodeContext, Finding, Job, ProgressEvent, TestSuiteResult


class Scanner(ABC):
    """A single security or review check. SRP: one scanner, one concern."""

    name: str

    @abstractmethod
    def scan(self, ctx: "CodeContext") -> list["Finding"]:
        """Return the findings this scanner detects in the given context."""


class LLMClient(ABC):
    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's reply to a single system+user prompt pair."""


class TestGenerator(ABC):
    @abstractmethod
    def generate(self, ctx: "CodeContext") -> "TestSuiteResult":
        """Generate, validate, and execute a test suite for the given context."""


class Reporter(ABC):
    @abstractmethod
    def publish(self, job_id: str, event: "ProgressEvent") -> None:
        """Push a progress event to anyone subscribed to this job."""


class Repository(ABC):
    @abstractmethod
    def save_job(self, job: "Job") -> None:
        """Persist (create or update) a job."""

    @abstractmethod
    def get_job(self, job_id: str) -> "Job | None":
        """Fetch a job by id, or None if it doesn't exist."""
