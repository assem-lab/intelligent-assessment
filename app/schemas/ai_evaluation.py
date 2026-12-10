
"""Pydantic schemas for AI-based assignment evaluation."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class CriterionScores(BaseModel):
    """Represent scores for all six assessment criteria."""

    correctness: int = Field(ge=0, le=40)
    code_quality: int = Field(ge=0, le=20)
    style: int = Field(ge=0, le=15)
    complexity: int = Field(ge=0, le=10)
    documentation: int = Field(ge=0, le=5)
    robustness: int = Field(ge=0, le=10)

    @property
    def total(self) -> int:
        """Calculate the sum of criterion scores."""
        return sum(self.model_dump().values())


class AssessmentIssue(BaseModel):
    """Describe an issue identified during assessment."""

    issue_type: str
    description: str
    criterion: str | None = None
    level: str | None = None


class AIEvaluationResult(BaseModel):
    """Represent a validated AI assessment result."""

    total_score: int = Field(ge=0, le=100)
    criterion_scores: CriterionScores
    issues: list[AssessmentIssue] = Field(default_factory=list)
    feedback: str

    @model_validator(mode="after")
    def validate_total_score(self):
        """Ensure total score matches the criterion scores."""
        if self.total_score != self.criterion_scores.total:
            raise ValueError(
                "total_score must equal the sum of criterion_scores"
            )

        return self
