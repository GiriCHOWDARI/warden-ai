"""Groq-backed LLMClient. Mirrors Relay's llm.py: wrap the call with tenacity
backoff, since the Groq free/on-demand tier's TPM limit is easy to hit."""
from __future__ import annotations

import os

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from warden.core.interfaces import LLMClient

DEFAULT_MODEL = "openai/gpt-oss-20b"


class GroqClient(LLMClient):
    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        from langchain_groq import ChatGroq

        self._model = ChatGroq(
            model=model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL),
            api_key=api_key or os.environ.get("GROQ_API_KEY"),
            temperature=0.1,
        )

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        from groq import RateLimitError
        from langchain_core.messages import HumanMessage, SystemMessage

        @retry(
            retry=retry_if_exception_type(RateLimitError),
            stop=stop_after_attempt(5),
            wait=wait_exponential(multiplier=1, min=1, max=20),
            reraise=True,
        )
        def _invoke():
            return self._model.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            )

        resp = _invoke()
        return resp.content if isinstance(resp.content, str) else str(resp.content)
