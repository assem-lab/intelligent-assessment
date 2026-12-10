
"""Tests for AI evaluation schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.ai_evaluation import (
    AIEvaluationResult,
    CriterionScores,
)


def valid_scores():
    return CriterionScores(
        correctness=40,
        code_quality=20,
        style=15,
        complexity=10,
        documentation=5,
        robustness=10,
    )


def test_valid_evaluation():
    scores = valid_scores()

    result = AIEvaluationResult(
        total_score=100,
        criterion_scores=scores,
        feedback="Все требования выполнены.",
    )

    assert result.total_score == 100
    assert scores.total == 100


def test_reject_incorrect_total():
    with pytest.raises(ValidationError):
        AIEvaluationResult(
            total_score=90,
            criterion_scores=valid_scores(),
            feedback="Test",
        )


def test_reject_score_above_maximum():
    with pytest.raises(ValidationError):
        CriterionScores(
            correctness=41,
            code_quality=20,
            style=15,
            complexity=10,
            documentation=5,
            robustness=10,
        )


def test_reject_negative_score():
    with pytest.raises(ValidationError):
        CriterionScores(
            correctness=-1,
            code_quality=20,
            style=15,
            complexity=10,
            documentation=5,
            robustness=10,
        )
