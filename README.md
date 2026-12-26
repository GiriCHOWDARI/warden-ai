# Warden

Agentic AI platform for code review, test generation, and security scanning —
a SOLID-designed, pluggable multi-agent pipeline, built as an open-source
showcase project.

> Status: implemented and live at
> https://warden-app-50049495432.development.catalystappsail.in — try
> `GET /healthz` or `POST /api/analyze`. See the design docs below before
> browsing the code — they explain *why* it's structured this way.

## What it does

Given a code submission (a pasted snippet, a diff, or a small repository),
Warden produces:

1. **A code review** — correctness, style, and design/SOLID-violation feedback.
2. **A generated test suite** — pytest tests for happy paths, edge cases, and
   boundary conditions, validated and executed in a sandbox.
3. **A security report** — static vulnerability findings plus known-CVE
   dependency findings, merged into an OWASP-style severity-ranked report
   (Critical / High / Medium / Low).

## Design docs

- [End-to-End Documentation](docs/DOCUMENTATION.md) — plain-language overview,
  architecture, and a glossary of every non-obvious term used in the project
  (LangGraph, reasoning-effort truncation, AppSail vendoring/ABI matching, and more).
- [High-Level Design](docs/HLD.md) — pipeline, actors, SOLID mapping, design
  patterns, deployment.
- [Low-Level Design](docs/LLD.md) — package layout, interfaces, data models,
  API surface, testing strategy.

## Stack

Python, FastAPI, LangGraph, Groq (LLM), OSV.dev (dependency CVEs), React +
Tailwind (dashboard), deployed on Zoho Catalyst AppSail.

## Deployment note

The repo's `requirements.txt` is a normal, pip-installable reference of the
runtime dependencies — use it to run Warden locally (`pip install -r
requirements.txt`).

The live deployment on Zoho Catalyst AppSail does **not** install from it,
though: AppSail's `build_path` only extracts the files you give it and runs
the startup command directly — it never runs `pip install`. So the actual
deployed bundle vendors every dependency's files flatly alongside `run.py`
(relying on Python's default `sys.path` behavior), built for the exact
Python ABI AppSail runs (`cp314` wheels, downloaded cross-platform with `pip
download --platform ... --python-version 3.14 --implementation cp --abi
cp314`, since compiled extensions like `pydantic_core` are ABI-specific).
That bundle isn't committed here — if you're deploying your own fork to
AppSail, you'll need to build it the same way.

## License

MIT — see [LICENSE](LICENSE).
