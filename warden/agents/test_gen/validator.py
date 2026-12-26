"""AST-based validation: reject generated test code that doesn't even parse,
or that has no test_* functions, before wasting a sandboxed execution on it."""
from __future__ import annotations

import ast


class ValidationError(Exception):
    pass


def validate(test_source: str) -> ast.Module:
    try:
        tree = ast.parse(test_source)
    except SyntaxError as exc:
        raise ValidationError(f"Generated test code has a syntax error: {exc}") from exc

    has_test_fn = any(
        isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        for node in ast.walk(tree)
    )
    if not has_test_fn:
        raise ValidationError("Generated test code defines no test_* function.")
    return tree
