from warden.agents.security.static_scanner import StaticPatternScanner
from warden.core.models import CodeContext


def _scan(code: str):
    ctx = CodeContext(source_path="x.py", language="python", content=code)
    return StaticPatternScanner().scan(ctx)


def test_detects_hardcoded_secret():
    findings = _scan('API_KEY = "sk-abcdef1234567890"\n')
    assert any(f.rule_id == "hardcoded-secret" for f in findings)


def test_detects_eval():
    findings = _scan("result = eval(user_input)\n")
    assert any(f.rule_id == "dangerous-eval" and f.severity.value == "high" for f in findings)


def test_detects_shell_injection():
    findings = _scan('subprocess.run(cmd, shell=True)\n')
    assert any(f.rule_id == "shell-injection" for f in findings)


def test_detects_weak_crypto():
    findings = _scan("h = hashlib.md5(pw.encode())\n")
    assert any(f.rule_id == "weak-crypto" for f in findings)


def test_clean_code_has_no_findings():
    findings = _scan("def add(a, b):\n    return a + b\n")
    assert findings == []


def test_line_numbers_are_correct():
    code = "x = 1\ny = eval('2')\n"
    findings = _scan(code)
    eval_findings = [f for f in findings if f.rule_id == "dangerous-eval"]
    assert len(eval_findings) == 1
    assert eval_findings[0].line == 2
