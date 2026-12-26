"""Scanner plugin registry (Factory pattern). Adding a scanner means writing
one class and one register() call here — the orchestrator never changes.
See docs/LLD.md s4 (Open/Closed in concrete form)."""
from __future__ import annotations

from .interfaces import Scanner
from .models import CodeContext, Finding


class ScannerRegistry:
    def __init__(self) -> None:
        self._scanners: list[Scanner] = []

    def register(self, scanner: Scanner) -> None:
        self._scanners.append(scanner)

    def scan_all(self, ctx: CodeContext) -> list[Finding]:
        findings: list[Finding] = []
        for scanner in self._scanners:
            findings.extend(scanner.scan(ctx))
        return findings
