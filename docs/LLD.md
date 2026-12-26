# Warden — Low-Level Design

## 1. Package Layout

```
warden/
  core/
    interfaces.py        # Scanner, LLMClient, TestGenerator, Reporter, Repository ABCs
    models.py             # Pydantic data models (Finding, Job, results, enums)
    registry.py           # ScannerRegistry — plugin discovery/composition (Factory)
  agents/
    review_agent.py        # LLM-driven correctness/style/design review
    test_gen/
      prompt_builder.py     # builds generation prompts from parsed source
      generator.py           # calls LLMClient to produce candidate tests
      validator.py            # AST + syntax validation of generated code
      dedup.py                 # embedding-based duplicate removal
      executor.py               # sandboxed subprocess execution + coverage
    security/
      static_scanner.py      # rule engine: secrets, injection, unsafe eval, weak crypto
      dependency_scanner.py   # OSV.dev lookups for declared dependencies
      triage_agent.py          # LLM: merges findings, dedups, assigns severity
    aggregator.py           # merges review + tests + security into one Job
  llm/
    groq_client.py          # production LLMClient (Groq)
    fake_client.py           # deterministic test double (mirrors Relay's FakeLLMClient)
  graph.py                 # LangGraph wiring: nodes, edges, retry/conditional logic
  api/
    main.py                 # FastAPI app: REST + WebSocket endpoints
    schemas.py                # request/response Pydantic models (API layer only)
  storage/
    sqlite_repository.py    # Repository impl for local/dev
    catalyst_repository.py   # Repository impl for the deployed version
tests/
  unit/                    # one test file per agent/module, using fake_client + fake scanners
  fixtures/                # sample source files, recorded LLM responses
frontend/                 # React + Tailwind dashboard (submit job, live progress, report view)
```

## 2. Core Interfaces (`core/interfaces.py`)

```python
from abc import ABC, abstractmethod
from .models import Finding, CodeContext

class Scanner(ABC):
    """A single security or review check. SRP: one scanner, one concern."""
    name: str

    @abstractmethod
    def scan(self, ctx: CodeContext) -> list[Finding]: ...


class LLMClient(ABC):
    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str: ...


class TestGenerator(ABC):
    @abstractmethod
    def generate(self, ctx: CodeContext) -> "TestSuiteResult": ...


class Reporter(ABC):
    @abstractmethod
    def publish(self, job_id: str, event: "ProgressEvent") -> None: ...


class Repository(ABC):
    @abstractmethod
    def save_job(self, job: "Job") -> None: ...

    @abstractmethod
    def get_job(self, job_id: str) -> "Job | None": ...
```

Every agent and the orchestrator depend only on these abstractions (Dependency
Inversion). Concrete implementations are chosen and injected once, at startup,
in a small composition root (`api/main.py`'s app-factory), never constructed
ad hoc inside an agent.

## 3. Core Data Model (`core/models.py`)

```python
from enum import Enum
from pydantic import BaseModel

class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class Finding(BaseModel):
    id: str
    category: str          # "security" | "review" | "test"
    rule_id: str            # e.g. "hardcoded-secret", "sql-injection", "cve"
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
    status: str             # "queued" | "running" | "done" | "failed"
    review: ReviewResult | None = None
    tests: TestSuiteResult | None = None
    security: SecurityReport | None = None
    error: str | None = None
```

## 4. `ScannerRegistry` (Factory + Open/Closed)

```python
class ScannerRegistry:
    def __init__(self):
        self._scanners: list[Scanner] = []

    def register(self, scanner: Scanner) -> None:
        self._scanners.append(scanner)

    def scan_all(self, ctx: CodeContext) -> list[Finding]:
        findings = []
        for scanner in self._scanners:
            findings.extend(scanner.scan(ctx))
        return findings
```

Adding a new scanner (e.g. a future Semgrep-backed scanner) means writing one
class and one `registry.register(...)` call at the composition root — nothing
in `graph.py` or any other agent changes. This is the Open/Closed principle in
concrete form.

## 5. API Surface

```
POST /api/analyze
  body: { "source": "paste" | "github_url", "content"?: str, "repo_url"?: str }
  → { "job_id": str }

GET /api/jobs/{job_id}
  → Job (as above)

WS /ws/jobs/{job_id}
  → stream of { "agent": str, "status": "started"|"done"|"failed", "message": str }
```

## 6. Sandboxed Test Execution (v1)

Generated tests run via `subprocess.run(..., timeout=N)` with `resource.setrlimit`
caps on CPU time and memory, in a scratch directory discarded after the run.
This is explicitly a v1 trade-off: Catalyst AppSail already runs each deployed
instance in its own container, which covers the main isolation concern for a
hosted demo; a Docker-in-Docker sandbox is noted in the README as a stretch
goal, not silently assumed.

## 7. Testing Strategy

- Every agent/module gets a unit test using `FakeLLMClient` (deterministic,
  keyword-driven, same pattern as the Relay project) and fake scanners, so the
  suite runs offline with no network calls and no flakiness from model
  sampling.
- `ScannerRegistry` and the LangGraph wiring get tested with at least one real
  scanner swapped for a stub, to prove the Open/Closed claim holds in practice.
