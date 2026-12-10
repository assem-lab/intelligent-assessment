
"""Request schema for AI-assisted assessment."""

from pydantic import BaseModel, Field


class AIAssessmentRequest(BaseModel):
    """Represent code, task and teacher-provided tests."""

    task_description: str = Field(
        min_length=1,
        max_length=10000,
    )

    student_code: str = Field(
        min_length=1,
        max_length=50000,
    )

    test_cases: list[str] = Field(
        min_length=1,
        max_length=20,
    )

    language: str = "python"
