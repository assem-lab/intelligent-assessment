
"""API routes for the Intelligent Assessment System."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Submission
from app.db.session import get_db
from app.schemas.submission import SubmissionRequest
from app.schemas.submission_result import ExecutionResult, SubmissionResult
from app.services.code_analyzer import (
    analyze_python_complexity,
    analyze_python_quality,
    analyze_python_style,
)
from app.services.code_checker import check_python_syntax
from app.services.docker_runner import run_python_code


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
    """Analyze Python syntax, style, quality, and complexity."""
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


@router.post("/api/v1/submissions/assess")
def assess_submission(
    submission: SubmissionRequest,
    db: Session = Depends(get_db),
):
    """Analyze, execute, and persist a Python submission."""
    if submission.language.lower() != "python":
        raise HTTPException(
            status_code=400,
            detail="Currently, only Python is supported.",
        )

    code = submission.code
    syntax_result = check_python_syntax(code)

    if not syntax_result["syntax_valid"]:
        response = {
            "status": "failed",
            "syntax": syntax_result,
            "execution": None,
            "style": None,
            "quality": None,
            "complexity": None,
        }
    else:
        style_result = analyze_python_style(code)
        quality_result = analyze_python_quality(code)
        complexity_result = analyze_python_complexity(code)
        execution_result = run_python_code(code)

        response = {
            "status": (
                "completed"
                if execution_result["exit_code"] == 0
                and not execution_result["timed_out"]
                else "failed"
            ),
            "syntax": syntax_result,
            "execution": execution_result,
            "style": style_result,
            "quality": quality_result,
            "complexity": complexity_result,
        }

    db_submission = Submission(
        code=code,
        language=submission.language.lower(),
        status=response["status"],
        result=response,
    )

    try:
        db.add(db_submission)
        db.commit()
        db.refresh(db_submission)
    except Exception:
        db.rollback()
        raise

    response["submission_id"] = db_submission.id
    return response

@router.get("/api/v1/submissions")
def list_submissions(db: Session = Depends(get_db)):
    """Return saved submissions, newest first."""
    statement = select(Submission).order_by(
        Submission.created_at.desc()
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
@router.get("/api/v1/submissions")
def list_submissions(db: Session = Depends(get_db)):
    """Return saved submissions, newest first."""
    statement = (
        select(Submission)
        .order_by(Submission.created_at.desc())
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
