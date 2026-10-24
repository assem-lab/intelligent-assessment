
"""API routes for the Intelligent Assessment System."""

from fastapi import APIRouter, HTTPException

from app.schemas.submission import SubmissionRequest
from app.schemas.submission_result import ExecutionResult, SubmissionResult
from app.services.docker_runner import run_python_code
from app.services.code_analyzer import (
    analyze_python_complexity,
    analyze_python_quality,
    analyze_python_style,
)
from app.services.code_checker import check_python_syntax


router = APIRouter()


@router.get("/")
def read_root():
    """Return basic application information."""
    return {
        "message": "Intelligent Assessment System",
        "status": "ok",
        "version": "0.2.0",
    }


@router.get("/health")
def health_check():
    """Return the health status of the application."""
    return {"status": "healthy"}


@router.post(
    "/api/v1/submissions/preview",
    response_model=SubmissionResult,
)
def preview_submission(submission: SubmissionRequest):
    """Preview a submission and analyze Python syntax, style, and quality."""
    if submission.language.lower() != "python":
        return {
            "status": "unsupported",
            "message": "Currently, only Python is supported.",
        }

    code = submission.code
    result = check_python_syntax(code)

    if not result["syntax_valid"]:
        return {
            "status": "failed",
            **result,
        }

    style_result = analyze_python_style(code)
    quality_result = analyze_python_quality(code)
    complexity_result = analyze_python_complexity(code)

    return {
        "status": "received",
        **result,
        "line_count": len(code.splitlines()),
        "style_valid": style_result["style_valid"],
        "style_issues": style_result["issues"],
        "quality_valid": quality_result["quality_valid"],
        "quality_issues": quality_result["quality_issues"],
        "complexity": complexity_result["complexity"],
        "function_count": complexity_result["function_count"],
    }

@router.post(
    "/api/v1/submissions/execute",
    response_model=ExecutionResult,
)
def execute_submission(submission: SubmissionRequest):
    """Execute submitted Python code in a Docker container."""
    if submission.language.lower() != "python":
        raise HTTPException(
            status_code=400,
            detail="Currently, only Python is supported.",
        )

    return run_python_code(submission.code)
