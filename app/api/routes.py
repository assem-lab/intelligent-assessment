
from fastapi import APIRouter

from app.schemas.submission import SubmissionRequest
from app.schemas.submission_result import SubmissionResult
from app.services.code_checker import check_python_syntax


router = APIRouter()


@router.get("/")
def read_root():
    return {
        "message": "Intelligent Assessment System",
        "status": "ok",
        "version": "0.2.0",
    }


@router.get("/health")
def health_check():
    return {"status": "healthy"}


@router.post(
    "/api/v1/submissions/preview",
    response_model=SubmissionResult,
)
def preview_submission(submission: SubmissionRequest):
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

    return {
        "status": "received",
        **result,
        "line_count": len(code.splitlines()),
    }
