
"""Tests for AI score consistency checks."""

from app.services.score_consistency import check_score_consistency


def test_high_score_with_failed_tests():
    summary = {
        "tests_passed": 1,
        "tests_total": 3,
    }

    result = check_score_consistency(
        test_summary=summary,
        correctness_score=38,
    )

    assert result["consistent"] is False
    assert result["warning"] is not None


def test_high_score_with_all_tests_passed():
    summary = {
        "tests_passed": 3,
        "tests_total": 3,
    }

    result = check_score_consistency(
        test_summary=summary,
        correctness_score=38,
    )

    assert result["consistent"] is True
    assert result["warning"] is None


def test_no_functional_tests():
    summary = {
        "tests_passed": 0,
        "tests_total": 0,
    }

    result = check_score_consistency(
        test_summary=summary,
        correctness_score=40,
    )

    assert result["consistent"] is None
    assert result["warning"] is not None
