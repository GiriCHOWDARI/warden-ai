# Warden — End-to-End Technical Documentation

A plain-language companion to [`HLD.md`](./HLD.md) and [`LLD.md`](./LLD.md): what Warden does,
how its pieces fit together, and what every non-obvious term in the codebase actually means.

- **Live app:** https://warden-app-50049495432.development.catalystappsail.in
- **Source:** https://github.com/GiriCHOWDARI/warden-ai

## 1. Overview

Warden takes a piece of code — a pasted snippet, or a file plus its `requirements.txt` — and runs
it through three independent agents: a **code review** (correctness, style, SOLID-violation
feedback), a **generated pytest suite** (happy paths, edge cases, boundaries, actually executed in
a sandbox), and a **security report** (static vulnerability patterns plus known-CVE dependency
findings, merged into one OWASP-style severity ranking). It's built as an open-source showcase: a
modular LangGraph state machine rather than one monolithic LLM call, because that pluggability is
itself part of what it demonstrates.

## 2. Architecture

```
 React + Tailwind          FastAPI Backend                Groq LLM API
 Dashboard (SPA)   <----->  (Catalyst AppSail)   <----->  (review + test-gen)
                                   |     \
                                   |      \---------->  OSV.dev (dependency CVEs)
                                   |
                                   \------------------>  Sandboxed subprocess
                                                          (runs generated tests)
```

- **Dashboard** — React + Tailwind SPA served same-origin by the backend (mounted last, after every
  API route, so it only catches what an explicit route doesn't).
- **FastAPI backend** — exposes `POST /api/analyze` (runs the full pipeline synchronously) and a
  Scalar-rendered `/docs` reference.
- **Groq LLM (`openai/gpt-oss-20b`)** — powers the review agent and test generation, with a low
  reasoning-effort budget so it can't silently exhaust its token limit on hard chain-of-thought.
- **OSV.dev** — an open vulnerability database queried per pinned package in the submitted
  `requirements.txt`, independent of whatever the LLM says.
- **Sandboxed subprocess** — the generated test file is AST-validated, then actually executed in
  isolation, so "tests pass" means a real pytest run, not an LLM's claim.

### Pipeline

```
Ingest & Parse ──┬──► Review Agent ─────────────┐
                 ├──► Test-Gen Subgraph ─────────┼──► LLM Severity Triage ──► Job Result
                 └──► Security Subgraph ─────────┘     (merge + de-dup + score)
```

## 3. Terminology

| Term | What it means, and where Warden uses it |
|---|---|
| **LangGraph / StateGraph** | A library for building an LLM pipeline as an explicit graph of nodes and edges over shared state, instead of one long prompt or a hand-rolled chain of calls. Warden's nodes are Ingest, Review, Test-Gen, Security, and Triage. |
| **Static analysis / pattern scanning** | Finding problems by examining code's text/structure directly (e.g. a hardcoded secret, an unsafe `pickle.loads`) without running it. Independent of the LLM, so a finding doesn't depend on the model noticing it. |
| **OSV.dev / CVE** | An open vulnerability database (CVE = Common Vulnerabilities and Exposures). Warden queries it for every pinned dependency, so a finding like `django==2.0.1 → GHSA-2f9x-5v75-3qv4` is a real, published advisory — not an LLM guess. |
| **OWASP-style severity** | A Critical/High/Medium/Low ranking convention. Warden's triage step merges static, CVE, and LLM-sourced findings into one de-duplicated list ranked this way. |
| **SOLID principles** | Five OOP design guidelines aimed at code that's easy to extend without rewriting. Warden keeps scanners and the LLM client behind swappable interfaces so a new scanner or model provider can be added without touching the pipeline. |
| **Reasoning effort / chain-of-thought truncation** | Some LLMs emit a hidden "reasoning" draft before their real answer. On a hard or looping case this draft can consume the entire token budget, leaving the real answer empty. Fixed with a low `reasoning_effort`, a firm `max_tokens`, and an automatic retry on empty responses — reproduced and root-caused directly against the live Groq API. |
| **Retry with exponential backoff (`tenacity`)** | A failed call (rate limit, or the empty-completion case above) is retried a bounded number of times, waiting longer each attempt. |
| **AST validation** | Parsing generated code into its Abstract Syntax Tree before trusting it, to catch malformed LLM output as a parse error instead of a runtime crash later. Used on the generated test file before the sandbox runs it. |
| **Dependency vendoring / ABI matching** | Catalyst AppSail never runs `pip install` at deploy time — only what's already in the bundle runs. Every dependency, including compiled extensions like `pydantic_core`, is downloaded ahead of time and bundled flat. A real bug came from this: the bundle's `.so` files were built for Python 3.13 (`cp313`) while AppSail actually runs 3.14 (`cp314`) — a silent ABI mismatch that only showed as an obscure `ImportError` in the live logs, fixed by cross-downloading the correct `cp314` wheels. |
| **Scalar / OpenAPI** | OpenAPI is the schema FastAPI generates describing every endpoint, field and example. Scalar renders it as a readable, searchable reference page at `/docs`, replacing FastAPI's default Swagger UI. |

## 4. Technology stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python) |
| Agent orchestration | LangGraph (StateGraph) |
| Frontend | React 19 + TypeScript + Tailwind CSS v4 (Vite 8) |
| Hosting | Zoho Catalyst AppSail |
| LLM | Groq API (`openai/gpt-oss-20b`) via `langchain-groq` |
| Security data | OSV.dev dependency-CVE API + rule-based static scanner |
| API reference | Scalar (`scalar-fastapi`) |
| Retry handling | `tenacity` |
| Testing | pytest — 24 tests passing |

## 5. Testing and live verification

- **24 passed** across the unit suite (review agent, Groq client retry/reasoning-budget behavior,
  API docs/OpenAPI metadata, and more).
- A live `/api/analyze` call against a real vulnerable payload (`django==2.0.1`,
  `requests==2.18.0`) returned 53 genuine security findings — 1 critical, 1 high, 51 medium, every
  one a distinct, real OSV.dev CVE ID — plus 8 real LLM-generated review findings with line
  references, confirmed directly in a browser.
- An intermittent Groq failure (empty completions from exhausted reasoning-token budgets) was
  reproduced against the live API, fixed, and re-verified with repeated clean runs.
- A genuine AppSail deployment failure (the Python 3.13-vs-3.14 ABI mismatch above) was diagnosed by
  comparing against another already-working deployment's artifacts, not by guesswork.

## 6. Deployment

Every dependency, including compiled extensions, is downloaded ahead of time for AppSail's exact
runtime (`cp314`) and platform, then vendored flatly into the deploy bundle alongside the app's own
code — because AppSail only runs what's already in the bundle, never `pip install`. Each deployment
is verified live afterwards: health check, a real `/api/analyze` call, the Scalar docs page, and the
dashboard, each checked directly rather than assumed from a successful deploy message.
