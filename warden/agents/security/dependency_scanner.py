"""Dependency CVE scanner (Strategy implementation of Scanner). Queries the
free, keyless OSV.dev batch API for known vulnerabilities in requirements.txt
pins. See docs/HLD.md "Security scope" s2."""
from __future__ import annotations

import re
import uuid

import requests

from warden.core.interfaces import Scanner
from warden.core.models import CodeContext, Finding, Severity

OSV_BATCH_URL = "https://api.osv.dev/v1/querybatch"
OSV_VULN_URL = "https://api.osv.dev/v1/vulns/{id}"

_PIN_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([A-Za-z0-9_.\-]+)")


def _parse_requirements(content: str) -> list[tuple[str, str]]:
    pins: list[tuple[str, str]] = []
    for line in content.splitlines():
        line = line.split("#", 1)[0].strip()
        m = _PIN_RE.match(line)
        if m:
            pins.append((m.group(1), m.group(2)))
    return pins


def _osv_severity(vuln: dict) -> Severity:
    for sev in vuln.get("severity", []):
        score = str(sev.get("score", ""))
        try:
            cvss = float(score.split("/")[-1]) if "/" in score else float(score)
        except ValueError:
            continue
        if cvss >= 9.0:
            return Severity.CRITICAL
        if cvss >= 7.0:
            return Severity.HIGH
        if cvss >= 4.0:
            return Severity.MEDIUM
        return Severity.LOW
    # OSV entries with no parseable CVSS still represent a known vuln.
    return Severity.MEDIUM


class DependencyCveScanner(Scanner):
    name = "dependency-cve"

    def __init__(self, timeout: float = 10.0) -> None:
        self._timeout = timeout

    def scan(self, ctx: CodeContext) -> list[Finding]:
        if not ctx.source_path.endswith("requirements.txt"):
            return []
        pins = _parse_requirements(ctx.content)
        if not pins:
            return []

        queries = [
            {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
            for name, version in pins
        ]
        try:
            resp = requests.post(
                OSV_BATCH_URL, json={"queries": queries}, timeout=self._timeout
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
        except requests.RequestException:
            # Network/OSV outage shouldn't crash the whole scan; report nothing
            # for this scanner rather than failing the job (Liskov-safe no-op).
            return []

        findings: list[Finding] = []
        for (name, version), result in zip(pins, results):
            for vuln_ref in result.get("vulns", []):
                vuln_id = vuln_ref.get("id", "UNKNOWN")
                summary = vuln_ref.get("summary") or f"Known vulnerability {vuln_id}"
                findings.append(
                    Finding(
                        id=str(uuid.uuid4()),
                        category="security",
                        rule_id=vuln_id,
                        severity=_osv_severity(vuln_ref),
                        message=f"{name}=={version}: {summary}",
                        file=ctx.source_path,
                        suggested_fix=f"Upgrade {name} past the affected range (see {vuln_id} on osv.dev).",
                    )
                )
        return findings
