
"""Request schemas for code submissions."""

from pydantic import BaseModel, Field


class SubmissionRequest(BaseModel):
    """Represent a student's submitted source code."""

    code: str = Field(min_length=1, max_length=50000)
    language: str = "python"
