
"""API routes for the Intelligent Assessment System."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models import Submission
from app.db.session import get_db
from app.schemas.ai_assessment_request import AIAssessmentRequest
from app.schemas.submission import SubmissionRequest
from app.schemas.submission_result import ExecutionResult, SubmissionResult
from app.services.ai_feedback import generate_ai_feedback
from app.services.assessment_pipeline import assess_python_submission
from app.services.code_analyzer import (
    analyze_python_complexity,
    analyze_python_quality,
    analyze_python_style,
)
from app.services.code_checker import check_python_syntax
from app.services.docker_runner import run_python_code


router = APIRouter()


def _require_python(language: str) -> None:
    """Reject unsupported languages for execution and full assessment."""
    if language.strip().lower() != "python":
        raise HTTPException(
            status_code=400,
            detail="Currently, only Python is supported.",
        )


def _execution_succeeded(result: dict) -> bool:
    """Return whether execution completed successfully without timing out."""
    return (
        result.get("exit_code") == 0
        and result.get("timed_out") is False
    )


def _run_code(code: str) -> dict:
    """Run submitted code and handle execution service errors."""
    try:
        return run_python_code(code)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Code execution service is temporarily unavailable.",
        ) from exc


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
    """Analyze Python code without executing or saving it."""
    if submission.language.strip().lower() != "python":
        return {
            "status": "unsupported",
            "message": "Currently, only Python is supported.",
            "syntax_valid": False,
            "error": None,
            "line_count": len(submission.code.splitlines()),
        }

    code = submission.code
    syntax_result = check_python_syntax(code)

    if not syntax_result["syntax_valid"]:
        return {
            "status": "failed",
            **syntax_result,
            "line_count": len(code.splitlines()),
        }

    style_result = analyze_python_style(code)
    quality_result = analyze_python_quality(code)
    complexity_result = analyze_python_complexity(code)

    feedback_result = generate_ai_feedback(
        style_issues=style_result["issues"],
        quality_issues=quality_result["quality_issues"],
    )

    return {
        "status": "received",
        **syntax_result,
        "line_count": len(code.splitlines()),
        "style_valid": style_result["style_valid"],
        "style_issues": style_result["issues"],
        "quality_valid": quality_result["quality_valid"],
        "quality_issues": quality_result["quality_issues"],
        "complexity": complexity_result["complexity"],
        "function_count": complexity_result["function_count"],
        "feedback": feedback_result,
    }


@router.post(
    "/api/v1/submissions/execute",
    response_model=ExecutionResult,
)
def execute_submission(submission: SubmissionRequest):
    """Execute submitted Python code in a Docker container."""
    _require_python(submission.language)
    return _run_code(submission.code)


@router.post("/api/v1/submissions/assess")
def assess_submission(
    submission: SubmissionRequest,
    db: Session = Depends(get_db),
):
    """Analyze, execute, and save a Python submission."""
    _require_python(submission.language)

    code = submission.code
    syntax_result = check_python_syntax(code)

    if not syntax_result["syntax_valid"]:
        feedback_result = generate_ai_feedback(
            syntax_error=syntax_result.get("error")
        )

        response = {
            "status": "failed",
            "syntax": syntax_result,
            "execution": None,
            "style": None,
            "quality": None,
            "complexity": None,
            "feedback": feedback_result,
            "line_count": len(code.splitlines()),
        }
    else:
        style_result = analyze_python_style(code)
        quality_result = analyze_python_quality(code)
        complexity_result = analyze_python_complexity(code)
        execution_result = _run_code(code)

        feedback_result = generate_ai_feedback(
            style_issues=style_result["issues"],
            quality_issues=quality_result["quality_issues"],
        )

        response = {
            "status": (
                "completed"
                if _execution_succeeded(execution_result)
                else "failed"
            ),
            "syntax": syntax_result,
            "execution": execution_result,
            "style": style_result,
            "quality": quality_result,
            "complexity": complexity_result,
            "feedback": feedback_result,
            "line_count": len(code.splitlines()),
        }

    db_submission = Submission(
        code=code,
        language=submission.language.strip().lower(),
        status=response["status"],
        result=response,
    )

    try:
        db.add(db_submission)
        db.commit()
        db.refresh(db_submission)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Could not save the submission. Please try again.",
        ) from exc

    response["submission_id"] = db_submission.id
    return response


@router.get("/api/v1/submissions")
def list_submissions(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return saved submissions with pagination, newest first."""
    statement = (
        select(Submission)
        .order_by(Submission.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    submissions = db.scalars(statement).all()

    return [
        {
            "id": item.id,
            "code": item.code,
            "language": item.language,
            "status": item.status,
            "result": item.result,
            "created_at": item.created_at,
        }
        for item in submissions
    ]


@router.post("/api/v1/submissions/assess-ai")
def assess_submission_with_ai(
    submission: AIAssessmentRequest,
):
    """Assess Python code using Docker tests and Qwen."""
    _require_python(submission.language)

    try:
        result = assess_python_submission(
            task_description=submission.task_description,
            student_code=submission.student_code,
            test_cases=submission.test_cases,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="AI assessment service is temporarily unavailable.",
        ) from exc

    return result


@router.get("/api/v1/submissions/{submission_id}")
def get_submission(
    submission_id: int,
    db: Session = Depends(get_db),
):
    """Return one saved submission by ID."""
    submission = db.get(Submission, submission_id)

    if submission is None:
        raise HTTPException(
            status_code=404,
            detail="Submission not found",
        )

    return {
        "id": submission.id,
        "code": submission.code,
        "language": submission.language,
        "status": submission.status,
        "result": submission.result,
        "created_at": submission.created_at,
    }
