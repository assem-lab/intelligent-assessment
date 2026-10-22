
import ast


def check_python_syntax(code: str) -> dict:
    """Check Python code for syntax errors."""

    try:
        ast.parse(code)
    except SyntaxError as error:
        return {
            "syntax_valid": False,
            "error": {
                "message": error.msg,
                "line": error.lineno,
                "column": error.offset,
            },
        }

    return {
        "syntax_valid": True,
        "message": "No syntax errors detected.",
    }
