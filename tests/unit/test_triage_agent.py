import json

from warden.agents.security.triage_agent import SecurityTriageAgent
from warden.core.models import CodeContext, Finding, Severity
from warden.llm.fake_client import FakeLLMClient


def _finding(rule_id, severity, msg="m", line=None, file="x.py"):
    return Finding(id=rule_id, category="security", rule_id=rule_id, severity=severity, message=msg, file=file, line=line)


def test_no_findings_short_circuits_without_calling_llm():
    llm = FakeLLMClient(fixed_response="[]")
    report = SecurityTriageAgent(llm).triage(CodeContext(source_path="x.py", language="python", content=""), [])
    assert report.findings == []
    assert llm.calls == []


def test_dedupes_identical_findings_before_calling_llm():
    llm = FakeLLMClient(fixed_response=json.dumps([{"rule_id": "r1", "severity": "high", "message": "merged"}]))
    dup = [_finding("r1", Severity.HIGH, line=1), _finding("r1", Severity.HIGH, line=1)]
    report = SecurityTriageAgent(llm).triage(CodeContext(source_path="x.py", language="python", content=""), dup)
    # Only one deduped finding should have been sent to the LLM.
    sent_payload = json.loads(llm.calls[0][1])
    assert len(sent_payload) == 1
    assert report.high_count == 1


def test_llm_failure_falls_back_to_raw_deduped_findings():
    llm = FakeLLMClient(fixed_response="not valid json")
    raw = [_finding("r1", Severity.CRITICAL), _finding("r2", Severity.MEDIUM)]
    report = SecurityTriageAgent(llm).triage(CodeContext(source_path="x.py", language="python", content=""), raw)
    assert report.critical_count == 1
    assert report.medium_count == 1
    assert len(report.findings) == 2


def test_counts_match_final_severities():
    llm = FakeLLMClient(
        fixed_response=json.dumps(
            [
                {"rule_id": "r1", "severity": "critical", "message": "a"},
                {"rule_id": "r2", "severity": "low", "message": "b"},
            ]
        )
    )
    raw = [_finding("r1", Severity.HIGH), _finding("r2", Severity.HIGH)]
    report = SecurityTriageAgent(llm).triage(CodeContext(source_path="x.py", language="python", content=""), raw)
    assert report.critical_count == 1
    assert report.low_count == 1
    assert report.high_count == 0
