import json

from warden.agents.review_agent import ReviewAgent
from warden.core.models import CodeContext
from warden.llm.fake_client import FakeLLMClient


def test_parses_well_formed_llm_response():
    llm = FakeLLMClient(
        fixed_response=json.dumps(
            {
                "summary": "Looks fine overall.",
                "findings": [{"severity": "medium", "message": "No docstring", "line": 3}],
            }
        )
    )
    ctx = CodeContext(source_path="x.py", language="python", content="def f(): pass\n")
    result = ReviewAgent(llm).review(ctx)
    assert result.summary == "Looks fine overall."
    assert len(result.findings) == 1
    assert result.findings[0].category == "review"
    assert result.findings[0].severity.value == "medium"


def test_malformed_llm_response_degrades_gracefully():
    llm = FakeLLMClient(fixed_response="not json at all")
    ctx = CodeContext(source_path="x.py", language="python", content="def f(): pass\n")
    result = ReviewAgent(llm).review(ctx)
    assert result.findings == []
    assert "could not be completed" in result.summary


def test_parses_response_wrapped_in_markdown_fence():
    # Real LLMs sometimes ignore "reply ONLY with JSON" and wrap the object
    # in a ```json ... ``` fence, or add a sentence before/after it.
    payload = json.dumps(
        {
            "summary": "Looks fine overall.",
            "findings": [{"severity": "medium", "message": "No docstring", "line": 3}],
        }
    )
    llm = FakeLLMClient(fixed_response=f"Sure, here's the review:\n```json\n{payload}\n```")
    ctx = CodeContext(source_path="x.py", language="python", content="def f(): pass\n")
    result = ReviewAgent(llm).review(ctx)
    assert result.summary == "Looks fine overall."
    assert len(result.findings) == 1
    assert result.findings[0].message == "No docstring"
