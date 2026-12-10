"""Check student solutions using isolated Docker tests."""

from app.services.docker_runner import run_python_code


def check_solution(
    student_code: str,
    test_cases: list[str],
) -> dict:
    """Run each test in Docker and collect results."""

    results = []

    for test_case in test_cases:
        combined_code = student_code + "\n" + test_case

        execution = run_python_code(combined_code)

        passed = (
            execution["exit_code"] == 0
            and not execution["timed_out"]
        )

        results.append({
            "test": test_case,
            "passed": passed,
            "exit_code": execution["exit_code"],
            "stderr": execution["stderr"],
        })

    passed_count = sum(
        result["passed"] for result in results
    )

    return {
        "passed": passed_count,
        "total": len(test_cases),
        "results": results,
    }
    
def summarize_test_results(result: dict) -> dict:
    """Summarize functional test results for AI evaluation."""

    passed = result["passed"]
    total = result["total"]

    return {
        "tests_passed": passed,
        "tests_total": total,
        "tests_failed": total - passed,
        "all_tests_passed": (
            total > 0 and passed == total
        ),
        "has_test_evidence": total > 0,
    }

