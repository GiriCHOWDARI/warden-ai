from unittest.mock import patch

from warden.agents.security.dependency_scanner import DependencyCveScanner
from warden.core.models import CodeContext


def test_ignores_non_requirements_files():
    scanner = DependencyCveScanner()
    ctx = CodeContext(source_path="app.py", language="python", content="django==2.0.1\n")
    assert scanner.scan(ctx) == []


def test_parses_pinned_requirements_and_queries_osv():
    scanner = DependencyCveScanner()
    ctx = CodeContext(
        source_path="requirements.txt",
        language="text",
        content="django==2.0.1\n# a comment\nunpinned-package\nrequests==2.31.0\n",
    )

    fake_response_json = {
        "results": [
            {"vulns": [{"id": "GHSA-TEST-0001", "summary": "Test vuln", "severity": []}]},
            {"vulns": []},
        ]
    }

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return fake_response_json

    with patch("warden.agents.security.dependency_scanner.requests.post", return_value=FakeResponse()) as mock_post:
        findings = scanner.scan(ctx)

    # Only the two pinned packages (django, requests) are queried; "unpinned-package" is skipped.
    sent_queries = mock_post.call_args.kwargs["json"]["queries"]
    assert len(sent_queries) == 2
    assert sent_queries[0]["package"]["name"] == "django"

    assert len(findings) == 1
    assert findings[0].rule_id == "GHSA-TEST-0001"
    assert findings[0].category == "security"


def test_network_failure_returns_empty_not_raises():
    import requests

    scanner = DependencyCveScanner()
    ctx = CodeContext(source_path="requirements.txt", language="text", content="django==2.0.1\n")
    with patch(
        "warden.agents.security.dependency_scanner.requests.post",
        side_effect=requests.RequestException("boom"),
    ):
        assert scanner.scan(ctx) == []
