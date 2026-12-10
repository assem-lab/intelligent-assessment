
from app.services.ai_evaluator import build_evaluation_prompt


def test_docker_results_in_ai_prompt():
    summary = {
        "tests_passed": 1,
        "tests_total": 3,
        "tests_failed": 2,
        "all_tests_passed": False,
        "has_test_evidence": True,
    }

    prompt = build_evaluation_prompt(
        task_description="Написать функцию сложения двух чисел.",
        student_code="def add(a, b): return a - b",
        test_summary=summary,
    )

    assert '"tests_passed": 1' in prompt
    assert '"tests_failed": 2' in prompt
    assert '"has_test_evidence": true' in prompt
    assert "РЕЗУЛЬТАТЫ ФУНКЦИОНАЛЬНЫХ ТЕСТОВ" in prompt
