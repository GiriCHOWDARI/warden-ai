"""Test-generation subgraph: prompt -> generate -> validate -> sandbox execute."""
from __future__ import annotations

from warden.core.interfaces import LLMClient, TestGenerator
from warden.core.models import CodeContext, TestSuiteResult

from . import executor, generator, validator
from .validator import ValidationError


class LLMTestGenerator(TestGenerator):
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def generate(self, ctx: CodeContext) -> TestSuiteResult:
        test_source = generator.generate_test_source(self._llm, ctx)
        try:
            validator.validate(test_source)
        except ValidationError as exc:
            return TestSuiteResult(
                generated_code=test_source,
                tests_total=0,
                tests_passed=0,
                tests_failed=0,
                pass_rate=0.0,
            )
        total, passed, failed, _output = executor.execute(ctx.content, test_source)
        pass_rate = (passed / total) if total else 0.0
        return TestSuiteResult(
            generated_code=test_source,
            tests_total=total,
            tests_passed=passed,
            tests_failed=failed,
            pass_rate=pass_rate,
        )
