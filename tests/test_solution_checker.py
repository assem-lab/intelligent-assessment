"""Tests for the solution checker."""

from app.services import solution_checker


def test_correct_solution_passes(monkeypatch):
    def fake_run(code):
        return {
            "exit_code": 0,
            "stdout": "",
            "stderr": "",
            "timed_out": False,
        }

    monkeypatch.setattr(
        solution_checker, "run_python_code", fake_run
    )

    result = solution_checker.check_solution(
        "def add(a, b): return a + b",
        ["assert add(5, 3) == 8"],
    )

    assert result["passed"] == 1
    assert result["total"] == 1
    assert result["results"][0]["passed"] is True


def test_failed_solution_is_detected(monkeypatch):
    def fake_run(code):
        return {
            "exit_code": 1,
            "stdout": "",
            "stderr": "AssertionError",
            "timed_out": False,
        }

    monkeypatch.setattr(
        solution_checker, "run_python_code", fake_run
    )

    result = solution_checker.check_solution(
        "def add(a, b): return a - b",
        ["assert add(5, 3) == 8"],
    )

    assert result["passed"] == 0
    assert result["total"] == 1
    assert result["results"][0]["passed"] is False


def test_timeout_is_not_counted_as_pass(monkeypatch):
    def fake_run(code):
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": "Execution timed out.",
            "timed_out": True,
        }

    monkeypatch.setattr(
        solution_checker, "run_python_code", fake_run
    )

    result = solution_checker.check_solution(
        "while True: pass",
        ["assert True"],
    )

    assert result["passed"] == 0
    assert result["results"][0]["passed"] is False
    
from app.services.solution_checker import summarize_test_results


def test_summary_partial_success():
    result = summarize_test_results({
        "passed": 1,
        "total": 3,
        "results": [],
    })

    assert result["tests_passed"] == 1
    assert result["tests_failed"] == 2
    assert result["all_tests_passed"] is False


def test_summary_all_passed():
    result = summarize_test_results({
        "passed": 2,
        "total": 2,
        "results": [],
    })

    assert result["all_tests_passed"] is True
    assert result["has_test_evidence"] is True


def test_summary_no_tests():
    result = summarize_test_results({
        "passed": 0,
        "total": 0,
        "results": [],
    })

    assert result["all_tests_passed"] is False
    assert result["has_test_evidence"] is False

