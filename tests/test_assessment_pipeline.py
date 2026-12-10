
"""Tests for the combined assessment pipeline."""

from unittest.mock import Mock

from app.services import assessment_pipeline


def test_assessment_pipeline(monkeypatch):
    """Check that Docker results are passed to AI evaluation."""

    
    fake_test_result = {
        "passed": 1,
        "total": 2,
        "results": [
            {
                "test": "assert add(2, 3) == 5",
                "passed": False,
                "exit_code": 1,
                "stderr": "AssertionError",
            },
            {
                "test": "assert add(0, 0) == 0",
                "passed": True,
                "exit_code": 0,
                "stderr": "",
            },
        ],
    }


    fake_ai_result = Mock()

    fake_ai_result.model_dump.return_value = {
        "total_score": 60,
        "criterion_scores": {
            "correctness": 38,
            "code_quality": 10,
            "style": 5,
            "complexity": 3,
            "documentation": 2,
            "robustness": 2,
        },
        "feedback": "Требуется исправить решение.",
    }

    def fake_check_solution(student_code, test_cases):
        assert student_code == "def add(a, b): return a - b"
        assert len(test_cases) == 2
        return fake_test_result

    def fake_evaluate_python_code(
        task_description,
        student_code,
        test_summary=None,
    ):
        assert task_description == "Сложить два числа"
        assert test_summary["tests_passed"] == 1
        assert test_summary["tests_failed"] == 1
        return fake_ai_result

    monkeypatch.setattr(
        assessment_pipeline,
        "check_solution",
        fake_check_solution,
    )

    monkeypatch.setattr(
        assessment_pipeline,
        "evaluate_python_code",
        fake_evaluate_python_code,
    )

    result = assessment_pipeline.assess_python_submission(
        task_description="Сложить два числа",
        student_code="def add(a, b): return a - b",
        test_cases=[
            "assert add(2, 3) == 5",
            "assert add(0, 0) == 0",
        ],
    )

    assert result["test_summary"]["tests_passed"] == 1
    assert result["test_summary"]["tests_failed"] == 1
    assert result["ai_evaluation"]["total_score"] == 60

    assert result["score_consistency"]["consistent"] is False
    assert result["score_consistency"]["warning"] is not None

    
def test_pipeline_returns_detailed_results(monkeypatch):
    """Check that detailed Docker results are returned."""

    fake_results = [
        {
            "test": "assert add(2, 3) == 5",
            "passed": False,
            "exit_code": 1,
            "stderr": "AssertionError",
        }
    ]

    monkeypatch.setattr(
        assessment_pipeline,
        "check_solution",
        lambda student_code, test_cases: {
            "passed": 0,
            "total": 1,
            "results": fake_results,
        },
    )

    fake_ai = Mock()
    fake_ai.model_dump.return_value = {
        "total_score": 50,
        "criterion_scores": {"correctness": 20},
    }

    monkeypatch.setattr(
        assessment_pipeline,
        "evaluate_python_code",
        lambda **kwargs: fake_ai,
    )

    result = assessment_pipeline.assess_python_submission(
        task_description="Сложить два числа",
        student_code="def add(a, b): return a - b",
        test_cases=["assert add(2, 3) == 5"],
    )

    assert result["test_results"] == fake_results
    assert result["test_results"][0]["passed"] is False
    assert result["test_results"][0]["exit_code"] == 1

