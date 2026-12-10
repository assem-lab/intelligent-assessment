
"""Generate student-friendly feedback using local Ollama, with rule-based fallback."""

import json
import urllib.error
import urllib.request
from typing import Any


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "qwen2.5-coder:3b"
OLLAMA_TIMEOUT = 45


def _generate_rule_based_feedback(
    style_issues: list[str] | None = None,
    quality_issues: list[dict[str, Any]] | None = None,
    syntax_error: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Create feedback without an LLM when Ollama is unavailable."""
    feedback: list[dict[str, Any]] = []

    if syntax_error:
        message = syntax_error.get("message", "Unknown syntax error")
        line = syntax_error.get("line")
        feedback.append({
            "category": "syntax",
            "severity": "error",
            "message": message,
            "explanation": (
                f"Python could not parse the code: {message}"
                + (f" Check line {line}." if line else "")
            ),
            "suggestion": "Correct the syntax error before running the code.",
        })

    for issue in style_issues or []:
        parts = issue.split(":", 3)
        code = parts[0] if parts else "style"
        line_text = parts[1] if len(parts) > 1 else None
        description = parts[3] if len(parts) > 3 else issue

        if code == "W292":
            explanation = "The file does not end with a newline."
            suggestion = "Add a newline at the end of the file."
        elif code == "E302":
            explanation = "A function or class may need more blank lines before it."
            suggestion = "Add two blank lines before a top-level function or class."
        elif code == "E305":
            explanation = "A function or class may need more blank lines after it."
            suggestion = "Add two blank lines after the function or class."
        else:
            explanation = description
            suggestion = "Review this style warning and adjust the code."

        feedback.append({
            "category": "style",
            "severity": "warning",
            "code": code,
            "line": int(line_text) if line_text and line_text.isdigit() else None,
            "message": description,
            "explanation": explanation,
            "suggestion": suggestion,
        })

    for issue in quality_issues or []:
        symbol = issue.get("symbol") or "quality_issue"
        message = issue.get("message") or "Code quality issue detected."
        line = issue.get("line")

        if symbol == "undefined-variable":
            explanation = "A variable is used before Python can find its definition."
            suggestion = "Check the variable name and make sure it is defined."
        elif symbol == "missing-function-docstring":
            explanation = "The function has no docstring explaining its purpose."
            suggestion = "Add a short docstring inside the function."
        elif symbol == "missing-module-docstring":
            explanation = "The Python file has no module-level docstring."
            suggestion = "Add a short description at the top of the file."
        elif symbol == "missing-final-newline":
            explanation = "The file does not end with a newline."
            suggestion = "Add a newline at the end of the file."
        else:
            explanation = message
            suggestion = "Review the reported issue and consider how to resolve it."

        feedback.append({
            "category": "quality",
            "severity": "warning",
            "code": symbol,
            "line": line,
            "message": message,
            "explanation": explanation,
            "suggestion": suggestion,
        })

    return feedback


def _normalize_russian_feedback(text: str) -> str:
    """Fix known awkward Russian phrases in generated feedback."""
    replacements = {
        "Функция или класс может требовать больше пустых строк после него.": "После определения функции или класса нужно оставить две пустые строки.",
        "Добавьте две пустые строки после функции или класса.": "Добавьте две пустые строки после определения функции или класса.",
        "модульного документа": "документирующей строки модуля (docstring)",
        "модульный документ": "документирующая строка модуля (docstring)",
        "не имеет модульного документа": "не содержит документирующей строки модуля (docstring)",
        "не имеет документа, который объясняет ее назначение": "не содержит документирующей строки (docstring), описывающей её назначение",
        "короткое документа": "короткую документирующую строку (docstring)",
        "два пустых отступа": "две пустые строки",
    }

    normalized = text
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)

    return normalized

def _improve_feedback_with_ollama(
    feedback: list[dict[str, Any]],
) -> list[dict[str, Any]] | None:
    """Ask local Qwen to improve explanations without changing detected issues."""
    if not feedback:
        return feedback

    prompt = (
        "You are an assistant for a Python programming assignment assessment system. "
        "For each supplied issue, write a clear, concise explanation in Russian "
        "for a beginner and a practical correction suggestion in Russian. "
        "Do not invent errors, change issue categories, change line numbers, "
        "or claim that code was executed. Preserve the number and order of issues. "
        "Return ONLY a JSON object with a 'feedback' array. Each array item must "
        "contain only 'explanation' and 'suggestion' string fields.\n\n"
        "Issues:\n" + json.dumps(feedback, ensure_ascii=False)
    )
    payload = {
        "model": OLLAMA_MODEL,
                "system": (
            "Ты русскоязычный помощник преподавателя Python, "
            "который объясняет ошибки начинающим программистам. "
            "Всегда пиши грамотным, естественным и понятным русским языком. "
            "Используй правильные технические термины Python. "
            "Например, говори 'две пустые строки', а не 'два пустых отступа'; "
            "говори 'документирующая строка (docstring)', а не 'модульный документ'. "
            "Объясняй проблему простыми словами и давай конкретный способ исправления. "
            "Не используй буквальные или неестественные переводы английских терминов. "
            "Не выдумывай ошибки, не меняй категории проблем, номера строк "
            "и исходные данные обнаруженных проблем. "
            "Не утверждай, что код был выполнен, если это не подтверждено результатами. "
            "Пиши объяснения и рекомендации только на русском языке."
        ),
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=OLLAMA_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))

        model_output = json.loads(result["response"])
        suggestions = model_output.get("feedback")

        if not isinstance(suggestions, list) or len(suggestions) != len(feedback):
            return None

        improved = []
        for original, suggestion in zip(feedback, suggestions):
            if not isinstance(suggestion, dict):
                return None

            explanation = suggestion.get("explanation")
            correction = suggestion.get("suggestion")

            if not isinstance(explanation, str) or not isinstance(correction, str):
                return None
            if not explanation.strip() or not correction.strip():
                return None

            item = dict(original)
            item["explanation"] = _normalize_russian_feedback(explanation.strip())
            item["suggestion"] = _normalize_russian_feedback(correction.strip())
            improved.append(item)

        return improved

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ):
        return None


def generate_ai_feedback(
    style_issues: list[str] | None = None,
    quality_issues: list[dict[str, Any]] | None = None,
    syntax_error: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate feedback with local Qwen, falling back to deterministic rules."""
    feedback = _generate_rule_based_feedback(
        style_issues=style_issues,
        quality_issues=quality_issues,
        syntax_error=syntax_error,
    )

    improved_feedback = _improve_feedback_with_ollama(feedback)

    if improved_feedback is not None:
        feedback = improved_feedback
        generator = f"ollama:{OLLAMA_MODEL}"
    else:
        generator = "rule_based_fallback"

    return {
        "feedback": feedback,
        "issue_count": len(feedback),
        "has_issues": bool(feedback),
        "generator": generator,
    }
