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


class _EmptyCompletion(Exception):
    """Raised (and retried) when the model burns its whole token budget on
    hidden reasoning and emits no final answer. See GroqClient docstring."""


class GroqClient(LLMClient):
    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        from langchain_groq import ChatGroq

        self._model = ChatGroq(
            model=model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL),
            api_key=api_key or os.environ.get("GROQ_API_KEY"),
            temperature=0.1,
            max_tokens=4096,
            # gpt-oss-20b is a reasoning model: it spends hidden
            # "reasoning_content" tokens before writing the final answer,
            # and on a long or looping chain of thought it can exhaust the
            # completion budget and return empty content. Our prompts only
            # need a short structured-JSON answer, not deep reasoning, so
            # keep the effort low to make that far less likely.
            reasoning_effort="low",
        )

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        from groq import RateLimitError
        from langchain_core.messages import HumanMessage, SystemMessage

        @retry(
            retry=retry_if_exception_type((RateLimitError, _EmptyCompletion)),
            stop=stop_after_attempt(5),
            wait=wait_exponential(multiplier=1, min=1, max=20),
            reraise=True,
        )
        def _invoke():
            resp = self._model.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            )
            content = resp.content if isinstance(resp.content, str) else str(resp.content)
            if not content.strip():
                # Retry rather than fail the whole job on a single empty
                # response: this is model stochasticity, not a hard error.
                raise _EmptyCompletion("Model returned empty content (reasoning truncation)")
            return content

        return _invoke()
