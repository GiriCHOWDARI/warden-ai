"""LLM-based code review agent. Produces a ReviewResult: a prose summary plus
structured Finding objects (category="review") so review issues render in the
same report shape as security findings. See docs/LLD.md s2."""
from __future__ import annotations

import json
import re
import uuid

from warden.core.interfaces import LLMClient
from warden.core.models import CodeContext, Finding, ReviewResult, Severity

_SYSTEM_PROMPT = (
    "You are a senior code reviewer. Review the given source file for bugs, "
    "unclear naming, missing error handling, and maintainability issues "
    "(NOT security - a separate scanner handles that). Reply ONLY with JSON: "
    '{"summary": str, "findings": [{"severity": "high"|"medium"|"low"|"info", '
    '"message": str, "line": int|null}]}. Keep summary to 2-3 sentences.'
)

# LLMs reliably follow "reply ONLY with JSON" most of the time, but not
# always: a markdown code fence or a stray sentence before/after the object
# is common enough in practice that treating it as a hard parse failure
# (and throwing away a perfectly good review) would be the wrong trade-off.
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)
_FIRST_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json(raw: str) -> dict:
    """Best-effort extraction of a JSON object from an LLM response that may
    wrap it in a markdown fence or surround it with prose. Raises
    json.JSONDecodeError (caught by the caller) if nothing parseable is
    found, same as a bare json.loads would."""
    candidates = [raw]
    fence_match = _FENCE_RE.search(raw)
    if fence_match:
        candidates.insert(0, fence_match.group(1))
    object_match = _FIRST_OBJECT_RE.search(raw)
    if object_match:
        candidates.insert(0, object_match.group(0))

    last_error: json.JSONDecodeError | None = None
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
    assert last_error is not None
    raise last_error


class ReviewAgent:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def review(self, ctx: CodeContext) -> ReviewResult:
        user_prompt = f"File: {ctx.source_path}\n\n```{ctx.language}\n{ctx.content}\n```"
        try:
            raw = self._llm.complete(_SYSTEM_PROMPT, user_prompt)
            data = _extract_json(raw)
            summary = str(data.get("summary", "")).strip()
            findings = [
                Finding(
                    id=str(uuid.uuid4()),
                    category="review",
                    rule_id="llm-review",
                    severity=Severity(item.get("severity", "low")),
                    message=item.get("message", ""),
                    file=ctx.source_path,
                    line=item.get("line"),
                )
                for item in data.get("findings", [])
            ]
            if not summary:
                summary = "Review completed; see findings."
            return ReviewResult(summary=summary, findings=findings)
        except Exception as exc:  # LLM call or parse failure: degrade, don't crash the job
            return ReviewResult(
                summary=f"Automated review could not be completed ({exc.__class__.__name__}).",
                findings=[],
            )
