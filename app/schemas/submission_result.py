
"""Response schemas for submission analysis."""

from typing import Literal

from pydantic import BaseModel


class SyntaxErrorDetail(BaseModel):
    """Describe a Python syntax error."""

    message: str
    line: int | None
    column: int | None


class SubmissionResult(BaseModel):
    """Represent the result of checking a submission."""

    status: Literal["received", "failed", "unsupported"]
    syntax_valid: bool | None = None
    message: str | None = None
    error: SyntaxErrorDetail | None = None
    line_count: int | None = None
    style_valid: bool | None = None
    style_issues: list[str] = []
