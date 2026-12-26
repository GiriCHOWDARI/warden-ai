"""Deterministic stand-in for LLMClient, used in unit tests so agent logic is
tested without network calls or Groq cost (mirrors Relay's FakeLLMClient)."""
from __future__ import annotations

from warden.core.interfaces import LLMClient


class FakeLLMClient(LLMClient):
    def __init__(self, fixed_response: str = "") -> None:
        self.fixed_response = fixed_response
        self.calls: list[tuple[str, str]] = []

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        return self.fixed_response
