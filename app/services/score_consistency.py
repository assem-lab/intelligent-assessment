
"""Check consistency between functional tests and AI scores."""


def check_score_consistency(
    test_summary: dict,
    correctness_score: float,
) -> dict:
    """Identify potentially inconsistent correctness scores."""

    total = test_summary["tests_total"]
    passed = test_summary["tests_passed"]

    if total == 0:
        return {
            "consistent": None,
            "warning": "Функциональные тесты отсутствуют.",
        }

    if passed < total and correctness_score >= 35:
        return {
            "consistent": False,
            "warning": (
                "AI выставил высокий балл за correctness, "
                "несмотря на проваленные функциональные тесты. "
                "Требуется проверка преподавателем."
            ),
        }

    return {
        "consistent": True,
        "warning": None,
    }
