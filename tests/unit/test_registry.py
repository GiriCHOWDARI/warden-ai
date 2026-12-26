"""Proves Open/Closed in practice: adding a new Scanner means writing one
class and calling register() — ScannerRegistry.scan_all never changes."""
from warden.core.interfaces import Scanner
from warden.core.models import CodeContext, Finding, Severity
from warden.core.registry import ScannerRegistry


class _AlwaysFindsOneThing(Scanner):
    name = "stub"

    def scan(self, ctx: CodeContext) -> list[Finding]:
        return [
            Finding(
                id="1", category="security", rule_id="stub-rule",
                severity=Severity.LOW, message="stub finding", file=ctx.source_path,
            )
        ]


def test_registry_runs_every_registered_scanner():
    registry = ScannerRegistry().register(_AlwaysFindsOneThing()).register(_AlwaysFindsOneThing())
    findings = registry.scan_all(CodeContext(source_path="x.py", language="python", content=""))
    assert len(findings) == 2  # both scanners ran; orchestrator code never changed


def test_empty_registry_returns_no_findings():
    assert ScannerRegistry().scan_all(CodeContext(source_path="x.py", language="python", content="")) == []
