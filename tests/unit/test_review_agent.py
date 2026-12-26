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
