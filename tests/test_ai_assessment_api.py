
"""Tests for the AI assessment API."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import router


app = FastAPI()
app.include_router(router)

client = TestClient(app)


def test_ai_assessment_rejects_unsupported_language():
    """Reject languages other than Python."""

    response = client.post(
        "/api/v1/submissions/assess-ai",
        json={
            "task_description": "Сложить два числа",
            "student_code": "function add(a, b) { return a + b; }",
            "test_cases": ["assert add(2, 3) == 5"],
            "language": "javascript",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Currently, only Python is supported."
    )
    
def test_ai_assessment_success(monkeypatch):
    """Check a successful AI assessment API response."""

    from app.api import routes

    fake_result = {
        "test_summary": {
            "tests_passed": 2,
            "tests_total": 2,
            "tests_failed": 0,
            "all_tests_passed": True,
            "has_test_evidence": True,
        },
        "test_results": [],
        "ai_evaluation": {
            "total_score": 95,
            "criterion_scores": {
                "correctness": 40,
                "code_quality": 20,
                "style": 15,
                "complexity": 10,
                "documentation": 5,
                "robustness": 5,
            },
            "issues": [],
            "feedback": "Решение соответствует заданию.",
        },
        "score_consistency": {
            "consistent": True,
            "warning": None,
        },
    }

    def fake_assess_python_submission(
        task_description,
        student_code,
        test_cases,
    ):
        assert task_description == "Сложить два числа"
        assert student_code == "def add(a, b): return a + b"
        assert len(test_cases) == 2
        return fake_result

    monkeypatch.setattr(
        routes,
        "assess_python_submission",
        fake_assess_python_submission,
    )

    response = client.post(
        "/api/v1/submissions/assess-ai",
        json={
            "task_description": "Сложить два числа",
            "student_code": "def add(a, b): return a + b",
            "test_cases": [
                "assert add(2, 3) == 5",
                "assert add(-2, 2) == 0",
            ],
            "language": "python",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["test_summary"]["tests_passed"] == 2
    assert data["ai_evaluation"]["total_score"] == 95
    assert data["score_consistency"]["consistent"] is True
    
def test_ai_assessment_service_unavailable(monkeypatch):
    """Return HTTP 503 when the AI assessment service fails."""

    from app.api import routes

    def fake_assess_python_submission(
        task_description,
        student_code,
        test_cases,
    ):
        raise RuntimeError("AI service unavailable")

    monkeypatch.setattr(
        routes,
        "assess_python_submission",
        fake_assess_python_submission,
    )

    response = client.post(
        "/api/v1/submissions/assess-ai",
        json={
            "task_description": "Сложить два числа",
            "student_code": "def add(a, b): return a + b",
            "test_cases": [
                "assert add(2, 3) == 5",
            ],
            "language": "python",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "AI assessment service is temporarily unavailable."
    )

