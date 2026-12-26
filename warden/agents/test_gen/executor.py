"""Sandboxed test execution: a resource/time-limited subprocess, not full
Docker-in-Docker. Documented trade-off (docs/HLD.md "Known v1 Limitations"):
acceptable because Catalyst AppSail already containerizes the whole process."""
from __future__ import annotations

import resource
import subprocess
import sys
import tempfile
from pathlib import Path


def _limit_resources() -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))


def execute(module_source: str, test_source: str, timeout_s: float = 10.0) -> tuple[int, int, int, str]:
    """Returns (tests_total, tests_passed, tests_failed, raw_output)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "module_under_test.py").write_text(module_source)
        (tmp_path / "test_generated.py").write_text(test_source)

        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "test_generated.py"],
                cwd=tmp_path,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                preexec_fn=_limit_resources if sys.platform != "win32" else None,
            )
        except subprocess.TimeoutExpired as exc:
            return (0, 0, 0, f"Execution timed out after {timeout_s}s: {exc}")

        output = proc.stdout + proc.stderr
        passed = output.count(" passed")
        total_line = [l for l in output.splitlines() if " passed" in l or " failed" in l]
        tests_passed = 0
        tests_failed = 0
        if total_line:
            import re

            m_pass = re.search(r"(\d+) passed", total_line[-1])
            m_fail = re.search(r"(\d+) failed", total_line[-1])
            tests_passed = int(m_pass.group(1)) if m_pass else 0
            tests_failed = int(m_fail.group(1)) if m_fail else 0
        return (tests_passed + tests_failed, tests_passed, tests_failed, output)
