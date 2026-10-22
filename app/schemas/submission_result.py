from typing import Literal

from pydantic import BaseModel


class SyntaxErrorDetail(BaseModel):
    message: str
    line: int | None
    column: int | None


class SubmissionResult(BaseModel):
    status: Literal["received", "failed", "unsupported"]
    syntax_valid: bool | None = None
    message: str | None = None
    error: SyntaxErrorDetail | None = None
    line_count: int | None = None
