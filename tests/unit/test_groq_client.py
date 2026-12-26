"""GroqClient retries an empty completion rather than failing the whole
job on one stochastic reasoning-truncation response from gpt-oss-20b (see
groq_client.py docstring and warden/agents/review_agent.py for the failure
mode this guards against)."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from warden.llm.groq_client import GroqClient


def _resp(content: str) -> SimpleNamespace:
    return SimpleNamespace(content=content)


# Skip tenacity's real exponential backoff in these tests (it would
# otherwise sleep for several seconds across the 5 retry attempts below).
_no_wait = patch("warden.llm.groq_client.wait_exponential", return_value=0)


@_no_wait
@patch("langchain_groq.ChatGroq")
def test_retries_once_on_empty_content_then_succeeds(mock_chat_groq_cls, _mock_wait):
    mock_model = MagicMock()
    mock_model.invoke.side_effect = [_resp(""), _resp('{"summary": "ok", "findings": []}')]
    mock_chat_groq_cls.return_value = mock_model

    client = GroqClient(api_key="test-key")
    result = client.complete("system", "user")

    assert result == '{"summary": "ok", "findings": []}'
    assert mock_model.invoke.call_count == 2


@_no_wait
@patch("langchain_groq.ChatGroq")
def test_raises_after_repeated_empty_content(mock_chat_groq_cls, _mock_wait):
    mock_model = MagicMock()
    mock_model.invoke.return_value = _resp("")
    mock_chat_groq_cls.return_value = mock_model

    client = GroqClient(api_key="test-key")
    with pytest.raises(Exception):
        client.complete("system", "user")

    # stop_after_attempt(5): the client gives up rather than retrying forever.
    assert mock_model.invoke.call_count == 5


@patch("langchain_groq.ChatGroq")
def test_configures_low_reasoning_effort_and_token_budget(mock_chat_groq_cls):
    GroqClient(api_key="test-key")

    _, kwargs = mock_chat_groq_cls.call_args
    assert kwargs["max_tokens"] == 4096
    assert kwargs["reasoning_effort"] == "low"
