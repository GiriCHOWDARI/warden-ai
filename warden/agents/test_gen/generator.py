"""Calls the LLM to draft a test file. Thin wrapper so TestGenerator (the
pipeline-facing class) can be unit-tested with a FakeLLMClient."""
from __future__ import annotations

from warden.core.interfaces import LLMClient
from warden.core.models import CodeContext

from . import prompt_builder


def generate_test_source(llm: LLMClient, ctx: CodeContext) -> str:
    raw = llm.complete(prompt_builder.SYSTEM_PROMPT, prompt_builder.build_prompt(ctx))
    # Strip accidental markdown fences; LLMs sometimes add them despite instructions.
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)
    return text
