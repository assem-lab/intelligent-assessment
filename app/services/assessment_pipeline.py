
"""Combine Docker functional tests with AI evaluation."""

from typing import Any

from app.services.ai_evaluator import evaluate_python_code
from app.services.solution_checker import (
    check_solution,
    summarize_test_results,
)
from app.services.score_consistency import check_score_consistency


def assess_python_submission(
    task_description: str,
    student_code: str,
    test_cases: list[str],
) -> dict[str, Any]:
    """Assess a Python submission using Docker and AI."""

    test_result = check_solution(
        student_code=student_code,
        test_cases=test_cases,
    )

    test_summary = summarize_test_results(test_result)

    ai_result = evaluate_python_code(
        task_description=task_description,
        student_code=student_code,
        test_summary=test_summary,
    )

    ai_data = ai_result.model_dump()

    correctness_score = ai_data["criterion_scores"]["correctness"]

    consistency = check_score_consistency(
        test_summary=test_summary,
        correctness_score=correctness_score,
    )

  
    return {
        "test_summary": test_summary,
        "test_results": test_result["results"],
        "ai_evaluation": ai_data,
        "score_consistency": consistency,
    }

