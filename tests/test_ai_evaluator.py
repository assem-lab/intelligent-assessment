"""Tests for the AI evaluation service."""

import pytest

from app.services.ai_evaluator import (
    build_evaluation_prompt,
    load_python_rubric,
)


def test_load_python_rubric():
    rubric = load_python_rubric()

    assert rubric["total_score"] == 100
    assert len(rubric["criteria"]) == 6

    maximum = sum(
        criterion["max_score"]
        for criterion in rubric["criteria"]
    )

    assert maximum == 100


def test_build_evaluation_prompt():
    task = "Написать функцию сложения двух чисел."
    code = "def add(a, b): return a + b"

    prompt = build_evaluation_prompt(task, code)

    assert isinstance(prompt, str)
    assert task in prompt
    assert code in prompt
    assert "correctness" in prompt
    assert "code_quality" in prompt
    assert "total_score" in prompt


def test_prompt_contains_evaluation_rules():
    prompt = build_evaluation_prompt(
        "Вычислить сумму двух чисел.",
        "print(2 + 3)",
    )

    assert "Не штрафуй за необязательные улучшения" in prompt
    assert "Не выдумывай результаты выполнения тестов" in prompt
    assert "documentation" in prompt


def test_missing_rubric_raises_error(monkeypatch, tmp_path):
    from app.services import ai_evaluator

    missing_path = tmp_path / "missing_rubric.json"

    monkeypatch.setattr(
        ai_evaluator,
        "RUBRIC_PATH",
        missing_path,
    )

    with pytest.raises(FileNotFoundError):
        load_python_rubric()
        
from app.services.ai_evaluator import analyze_code_structure


def test_analyze_valid_function():
    result = analyze_code_structure(
        "def add(a, b): return a + b"
    )

    assert result["syntax_valid"] is True
    assert result["has_function"] is True
    assert result["has_return"] is True


def test_analyze_function_with_wrong_logic():
    result = analyze_code_structure(
        "def add(a, b): return a - b"
    )

    assert result["syntax_valid"] is True
    assert result["has_function"] is True
    assert result["has_return"] is True


def test_analyze_invalid_syntax():
    result = analyze_code_structure(
        "def add(a, b) return a + b"
    )

    assert result["syntax_valid"] is False
    assert result["error"] is not None
    assert result["has_function"] is False
    assert result["has_return"] is False

