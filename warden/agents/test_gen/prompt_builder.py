"""Builds the prompt sent to the LLM for test generation. Isolated so the
prompt template can change without touching generation/validation logic."""
from __future__ import annotations

from warden.core.models import CodeContext

SYSTEM_PROMPT = (
    "You write pytest unit tests for the given Python source file. Cover the "
    "normal case, at least one edge case, and error handling for each public "
    "function. Reply with ONLY the test file's Python source code - no prose, "
    "no markdown fences. Import the module under test as `module_under_test` "
    "(it will be made importable under that name)."
)


def build_prompt(ctx: CodeContext) -> str:
    return f"Source file ({ctx.source_path}):\n\n{ctx.content}"
