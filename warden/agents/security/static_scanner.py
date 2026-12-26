"""Deterministic static pattern scanner (Strategy implementation of Scanner).
Rule-based on purpose: catching known-bad patterns in AI-generated code should
never depend on an LLM call succeeding. See docs/HLD.md "Security scope" s1."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

from warden.core.interfaces import Scanner
from warden.core.models import CodeContext, Finding, Severity


@dataclass(frozen=True)
class Rule:
    rule_id: str
    pattern: re.Pattern
    severity: Severity
    message: str
    suggested_fix: str | None = None


_RULES: list[Rule] = [
    Rule(
        "hardcoded-secret",
        re.compile(
            r"""(?i)\b(api[_-]?key|secret|password|token|access[_-]?key)\b\s*=\s*['"][^'"]{8,}['"]"""
        ),
        Severity.CRITICAL,
        "Hardcoded credential/secret literal.",
        "Load from an environment variable or a secrets manager instead.",
    ),
    Rule(
        "dangerous-eval",
        re.compile(r"\b(eval|exec)\s*\("),
        Severity.HIGH,
        "Use of eval()/exec() on dynamic input can lead to code injection.",
        "Replace with a safe parser (ast.literal_eval) or an explicit dispatch table.",
    ),
    Rule(
        "unsafe-deserialization",
        re.compile(r"\bpickle\.(load|loads)\s*\("),
        Severity.HIGH,
        "pickle.load/loads on untrusted data allows arbitrary code execution.",
        "Use a safe serialization format (json) or validate the source is trusted.",
    ),
    Rule(
        "yaml-unsafe-load",
        re.compile(r"\byaml\.load\s*\((?!.*Loader=yaml\.SafeLoader)"),
        Severity.MEDIUM,
        "yaml.load() without SafeLoader can execute arbitrary Python objects.",
        "Use yaml.safe_load() instead.",
    ),
    Rule(
        "shell-injection",
        re.compile(r"subprocess\.(run|call|Popen)\([^)]*shell\s*=\s*True"),
        Severity.HIGH,
        "subprocess call with shell=True risks shell injection if input is interpolated.",
        "Pass args as a list and set shell=False, or validate/escape input strictly.",
    ),
    Rule(
        "sql-string-format",
        re.compile(r"""(?i)(execute|cursor\.execute)\s*\(\s*f?['"].*%s.*['"]\s*%|execute\(\s*f['"]"""),
        Severity.HIGH,
        "SQL built via string formatting/f-strings risks SQL injection.",
        "Use parameterized queries (placeholders) instead of string interpolation.",
    ),
    Rule(
        "weak-crypto",
        re.compile(r"\bhashlib\.(md5|sha1)\s*\("),
        Severity.MEDIUM,
        "MD5/SHA1 are not safe for passwords or integrity-sensitive hashing.",
        "Use hashlib.sha256 or a password hash (bcrypt/argon2) as appropriate.",
    ),
    Rule(
        "path-traversal",
        re.compile(r"open\(\s*[^)]*request\.(args|form|json)"),
        Severity.MEDIUM,
        "Opening a file path built from request input risks path traversal.",
        "Validate/normalize the path and restrict it to an allowed base directory.",
    ),
    Rule(
        "assert-in-prod",
        re.compile(r"^\s*assert\s"),
        Severity.LOW,
        "assert statements are stripped when Python runs with -O; don't use for security checks.",
        "Raise an explicit exception instead of relying on assert.",
    ),
]


class StaticPatternScanner(Scanner):
    name = "static-pattern"

    def scan(self, ctx: CodeContext) -> list[Finding]:
        findings: list[Finding] = []
        lines = ctx.content.splitlines()
        for lineno, line in enumerate(lines, start=1):
            for rule in _RULES:
                if rule.pattern.search(line):
                    findings.append(
                        Finding(
                            id=str(uuid.uuid4()),
                            category="security",
                            rule_id=rule.rule_id,
                            severity=rule.severity,
                            message=rule.message,
                            file=ctx.source_path,
                            line=lineno,
                            suggested_fix=rule.suggested_fix,
                        )
                    )
        return findings
