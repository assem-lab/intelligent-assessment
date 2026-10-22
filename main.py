
from fastapi import FastAPI

from app.schemas.submission import SubmissionRequest
from app.services.code_checker import check_python_syntax


app = FastAPI(
    title="Intelligent Assessment System",
    description="Automated assessment of programming assignments",
    version="0.2.0",
)


@app.get("/")
def read_root():
    return {
        "message": "Intelligent Assessment System",
        "status": "ok",
        "version": "0.2.0",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/api/v1/submissions/preview")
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
