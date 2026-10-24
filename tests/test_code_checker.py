
from app.services.code_checker import check_python_syntax
from app.services.code_analyzer import analyze_python_style


def test_valid_python_code():
    result = check_python_syntax("def add(a, b): return a + b")

    assert result["syntax_valid"] is True
    assert result["message"] == "No syntax errors detected."


def test_invalid_python_code():
    result = check_python_syntax("def add(:")

    assert result["syntax_valid"] is False
    assert "error" in result
    assert result["error"]["message"]


def test_empty_code_is_valid_python_syntax():
    result = check_python_syntax("")

    assert result["syntax_valid"] is True


def test_valid_python_style():
    code = "def add(a, b):\n    return a + b\n"

    result = analyze_python_style(code)

    assert result["style_valid"] is True
    assert result["issues"] == []


def test_invalid_python_style():
    code = "x=1"

    result = analyze_python_style(code)

    assert result["style_valid"] is False
    assert len(result["issues"]) > 0
