"""Universal Gate D non-LLM citation and numeric verification gates."""

from .citation_linter import LintResult, LintViolation, lint_markdown_output

__all__ = ["LintResult", "LintViolation", "lint_markdown_output"]
