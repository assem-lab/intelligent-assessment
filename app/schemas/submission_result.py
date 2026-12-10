
"""Response schemas for submission analysis."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class SyntaxErrorDetail(BaseModel):
    """Describe a Python syntax error."""

    message: str
    line: int | None
    column: int | None


class QualityIssue(BaseModel):
    """Describe a code quality issue detected by Pylint."""

    line: int | None = None
    column: int | None = None
    type: str | None = None
    message: str
    symbol: str | None = None


class ComplexityDetail(BaseModel):
    """Describe the complexity of a function or code block."""

    type: str
    rank: str
    name: str
    complexity: int
    lineno: int
    endline: int


class FeedbackItem(BaseModel):
    """Describe one actionable piece of student feedback."""

    category: str
    severity: str
    code: str | None = None
    line: int | None = None
    message: str
    explanation: str
    suggestion: str


class FeedbackResult(BaseModel):
    """Represent generated feedback and its source."""

    feedback: list[FeedbackItem] = Field(default_factory=list)
    issue_count: int = 0
    has_issues: bool = False
    generator: str = "rule_based_fallback"


class SubmissionResult(BaseModel):
    """Represent the result of checking a submission."""

    status: Literal["received", "failed", "unsupported"]
    syntax_valid: bool | None = None
    message: str | None = None
    error: SyntaxErrorDetail | None = None
    line_count: int | None = None

    style_valid: bool | None = None
    style_issues: list[str] = Field(default_factory=list)

    quality_valid: bool | None = None
    quality_issues: list[QualityIssue] = Field(default_factory=list)

    complexity: list[ComplexityDetail] = Field(default_factory=list)
    function_count: int | None = None
    feedback: FeedbackResult | None = None


class ExecutionResult(BaseModel):
    """Represent the result of executing submitted Python code."""

    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
