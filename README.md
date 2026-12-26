# Warden

Agentic AI platform for code review, test generation, and security scanning —
a SOLID-designed, pluggable multi-agent pipeline, built as an open-source
showcase project.

> Status: architecture designed, implementation starting. See the design docs
> below before browsing the code — they explain *why* it's structured this way.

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

- [High-Level Design](docs/HLD.md) — pipeline, actors, SOLID mapping, design
  patterns, deployment.
- [Low-Level Design](docs/LLD.md) — package layout, interfaces, data models,
  API surface, testing strategy.

## Stack

Python, FastAPI, LangGraph, Groq (LLM), OSV.dev (dependency CVEs), React +
Tailwind (dashboard), deployed on Zoho Catalyst AppSail.

## License

MIT — see [LICENSE](LICENSE).
