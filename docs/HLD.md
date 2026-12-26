# Warden — High-Level Design

## 1. Purpose

Warden is an agentic platform that takes a piece of code (a pasted snippet, a diff,
or a small repository) and produces three things from it:

1. **A code review** — correctness, style, and design/SOLID-violation feedback.
2. **A generated test suite** — pytest tests covering happy paths, edge cases, and
   boundary conditions, validated and executed in a sandbox.
3. **A security report** — static vulnerability findings, known-CVE dependency
   findings, and an OWASP-style severity-ranked summary (Critical/High/Medium/Low).

It is designed as an open-source showcase: the architecture is deliberately
modular (SOLID, pluggable scanners/LLM backends) rather than a single monolithic
LLM call, because that pluggability is itself the point being demonstrated.

## 2. Actors & Interfaces

- **Web UI** (React + Tailwind) — paste code, upload a file, or submit a GitHub
  URL; watches a job's progress live; reads the final report.
- **REST API** (FastAPI)
  - `POST /api/analyze` — v1 implementation: synchronous. Submits code (and
    optionally a `requirements.txt`), runs the full LangGraph pipeline, and
    returns the complete `Job` (review + tests + security) in one response.
    Chosen for v1 because a single file/snippet analysis finishes in a few
    seconds, and a synchronous call is far easier to verify end-to-end (one
    `curl`, one response) than an async job + poll/WS round trip.
  - `GET /api/jobs/{id}` + **WebSocket** `/ws/jobs/{id}` — planned v2: once
    analysis covers whole repositories (longer-running), move to
    submit-job-and-poll/stream semantics. The `Job`/`Repository` abstractions
    are already shaped for this (see docs/LLD.md s2), so this is additive,
    not a rewrite.

## 3. Pipeline (LangGraph state machine)

```
Input (paste / diff / repo URL)
   │
   ▼
Ingest & Parse Node  (language detect, AST extraction, file walk)
   │
   ├──────────────┬──────────────────────┬─────────────────────────┐
   ▼              ▼                      ▼                         │
Review Agent   Test-Gen Subgraph     Security Subgraph              │
(LLM review)   Prompt → Generate →   Static Pattern Scanner         │
               AST-Validate → Dedup  Dependency CVE Scanner (OSV)   │
               → Sandbox Execute     ─┐                             │
               → Coverage            ├─► LLM Severity Triage        │
                                     ─┘   (merge + de-dup + score)  │
   │              │                      │                         │
   └──────────────┴──────────────────────┴─────────────────────────┘
                              ▼
                      Aggregator Node
                   (merges into one Job/Report)
                              ▼
                       Reporter Node
                 (persists + streams to client)
```

The three branches run as independent subgraphs so a slow/failed branch (e.g. a
flaky sandboxed test run) never blocks the other two; the Aggregator waits on
all three before producing the final report.

Chosen LangGraph (as in the Relay project) for the same reason: an explicit
state machine with conditional edges — e.g. the test-generation subgraph retries
on validation failure, same retry-loop pattern already proven there.

## 4. SOLID Mapping

| Principle | How Warden applies it |
|---|---|
| **S**ingle Responsibility | Each agent/class does exactly one job — `StaticPatternScanner` only pattern-scans, `DependencyCveScanner` only checks deps against OSV.dev, `SeverityTriageAgent` only merges+scores. Orchestration logic lives only in `graph.py`, never inside an agent. |
| **O**pen/Closed | New scanners, test frameworks, or LLM backends register as plugins implementing a shared interface via `ScannerRegistry` — the orchestrator never needs to change to add one. |
| **L**iskov Substitution | Any `Scanner` (regex-based, AST-based, LLM-based) is interchangeable behind `Scanner.scan(ctx) -> list[Finding]`. Any `LLMClient` (Groq, a fake/test double, a future local model) is interchangeable behind `LLMClient.complete(...)`. |
| **I**nterface Segregation | Narrow, single-purpose interfaces: `Scanner`, `TestGenerator`, `Reporter`, `LLMClient`, `Repository`. No fat "god" interface forces unrelated methods on an implementer. |
| **D**ependency Inversion | The orchestrator and agents depend on the abstractions above, injected via a composition root at startup — not on concrete classes. This is also what makes the suite unit-testable (inject a fake `LLMClient`/scanner, same pattern as Relay's `FakeLLMClient`). |

## 5. Design Patterns

- **Strategy** — interchangeable scanners, LLM backends, test frameworks.
- **Pipeline / Chain of Responsibility** — the LangGraph DAG itself.
- **Factory** — `ScannerRegistry` / `ReportBuilder` construct the right concrete
  objects from config at startup.
- **Observer** — per-agent progress events pushed to WebSocket subscribers.
- **Repository** — persistence (jobs, findings) sits behind an interface; SQLite
  locally, Zoho Catalyst Data Store in the deployed version — same split Sage
  and Relay already use.

## 6. Security-Scanning Scope (v1)

1. **Static pattern scanning** — deterministic, rule-based (not LLM, for speed
   and determinism): hardcoded secrets, SQL/command injection shapes, unsafe
   `eval`/`exec`/deserialization, path traversal, weak/broken crypto usage.
2. **Dependency CVE scanning** — parses `requirements.txt` / `package.json` and
   checks each pinned version against the [OSV.dev](https://osv.dev) API (free,
   keyless).
3. **LLM severity triage** — takes the raw static + dependency findings and
   produces the final OWASP-style report: de-duplicates, filters likely false
   positives with code context, and assigns Critical/High/Medium/Low.

## 7. Deployment

Same stack as the rest of the portfolio for consistency and a live demo link:
Groq for LLM calls, FastAPI + LangGraph backend, Zoho Catalyst AppSail for
hosting, Catalyst Data Store (or SQLite locally) for job persistence, React +
Tailwind frontend (in the spirit of the existing `ai-test-generation-agent`
dashboard, rebuilt against the new API).

## 8. Known v1 Limitations (stated up front, not hidden)

- Sandboxed test execution uses a resource/time-limited subprocess, not full
  Docker-in-Docker (Catalyst AppSail already runs each deployment in its own
  container, which covers the main isolation concern for v1).
- Python is the first fully-supported language; the `Scanner`/`TestGenerator`
  interfaces are designed so a JS/TS implementation can be added later without
  touching the orchestrator.
