
import ast

from fastapi import FastAPI
from pydantic import BaseModel, Field


app = FastAPI(
    title="Intelligent Assessment System",
    description="Automated assessment of programming assignments",
    version="0.2.0",
)


class SubmissionRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: str = "python"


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

    try:
        ast.parse(code)
    except SyntaxError as error:
        return {
            "status": "failed",
            "syntax_valid": False,
            "error": {
                "message": error.msg,
                "line": error.lineno,
                "column": error.offset,
            },
        }

    return {
        "status": "received",
        "syntax_valid": True,
        "line_count": len(code.splitlines()),
        "message": "No syntax errors detected.",
    }
