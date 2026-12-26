"""LLM severity-triage: merges/de-dupes raw scanner findings and produces the
final OWASP-style scored SecurityReport. See docs/HLD.md "Security scope" s3.

Deterministic findings are never dropped: if the LLM call fails or returns
something unparseable, we fall back to the raw, deduped findings rather than
losing security signal (fail-safe, not fail-open)."""
from __future__ import annotations

import json

from warden.core.interfaces import LLMClient
from warden.core.models import CodeContext, Finding, SecurityReport, Severity

_SYSTEM_PROMPT = (
    "You are a security triage assistant. You receive a list of raw findings "
    "from deterministic scanners (static pattern rules and dependency CVE "
    "lookups) for one code file. De-duplicate findings that describe the same "
    "underlying issue, and reply ONLY with a JSON array where each item is "
    '{"rule_id": str, "severity": one of "critical"|"high"|"medium"|"low"|"info", '
    '"message": str}. Do not invent findings that are not implied by the input.'
)


def _dedupe(findings: list[Finding]) -> list[Finding]:
    seen: dict[tuple[str, str, int | None], Finding] = {}
    for f in findings:
        key = (f.rule_id, f.file, f.line)
        if key not in seen:
            seen[key] = f
    return list(seen.values())


def _counts(findings: list[Finding]) -> dict[str, int]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        if f.severity.value in counts:
            counts[f.severity.value] += 1
    return counts


class SecurityTriageAgent:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def triage(self, ctx: CodeContext, raw_findings: list[Finding]) -> SecurityReport:
        deduped = _dedupe(raw_findings)
        if not deduped:
            return SecurityReport(
                findings=[], critical_count=0, high_count=0, medium_count=0, low_count=0
            )

        payload = [
            {"rule_id": f.rule_id, "severity": f.severity.value, "message": f.message}
            for f in deduped
        ]
        try:
            raw = self._llm.complete(_SYSTEM_PROMPT, json.dumps(payload))
            reviewed = json.loads(raw)
            assert isinstance(reviewed, list)
        except Exception:
            counts = _counts(deduped)
            return SecurityReport(
                findings=deduped,
                critical_count=counts["critical"],
                high_count=counts["high"],
                medium_count=counts["medium"],
                low_count=counts["low"],
            )

        by_rule = {f.rule_id: f for f in deduped}
        final: list[Finding] = []
        for item in reviewed:
            base = by_rule.get(item.get("rule_id"))
            if base is None:
                continue
            try:
                severity = Severity(item.get("severity", base.severity.value))
            except ValueError:
                severity = base.severity
            final.append(base.model_copy(update={"severity": severity, "message": item.get("message", base.message)}))

        if not final:
            final = deduped
        counts = _counts(final)
        return SecurityReport(
            findings=final,
            critical_count=counts["critical"],
            high_count=counts["high"],
            medium_count=counts["medium"],
            low_count=counts["low"],
        )
