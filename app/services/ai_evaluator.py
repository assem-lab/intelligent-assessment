
"""AI-based evaluation of Python programming assignments."""

import ast
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from app.schemas.ai_evaluation import (
    AIEvaluationResult,
    CriterionScores,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RUBRIC_PATH = (
    PROJECT_ROOT
    / "ai_training"
    / "rubrics"
    / "python_extended_rubric.json"
)

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "qwen2.5-coder:3b"
OLLAMA_TIMEOUT = 120


def load_python_rubric() -> dict[str, Any]:
    """Load the extended Python assessment rubric."""
    if not RUBRIC_PATH.exists():
        raise FileNotFoundError(
            f"Assessment rubric not found: {RUBRIC_PATH}"
        )

    with RUBRIC_PATH.open("r", encoding="utf-8-sig") as file:
        rubric = json.load(file)

    criteria = rubric.get("criteria", [])

    if len(criteria) != 6:
        raise ValueError(
            "Python rubric must contain exactly six criteria."
        )

    total_maximum = sum(
        criterion["max_score"]
        for criterion in criteria
    )

    if total_maximum != 100:
        raise ValueError(
            "The maximum rubric score must equal 100."
        )

    return rubric


def analyze_code_structure(code: str) -> dict[str, Any]:
    """Analyze Python syntax and basic code structure."""
    try:
        tree = ast.parse(code)

    except SyntaxError as error:
        return {
            "syntax_valid": False,
            "error": error.msg,
            "has_function": False,
            "has_return": False,
        }

    return {
        "syntax_valid": True,
        "error": None,
        "has_function": any(
            isinstance(node, ast.FunctionDef)
            for node in ast.walk(tree)
        ),
        "has_return": any(
            isinstance(node, ast.Return)
            for node in ast.walk(tree)
        ),
    }


def build_evaluation_prompt(
    task_description: str,
    student_code: str,
    test_summary: dict[str, Any] | None = None,
) -> str:
    """Build an evaluation prompt using rubric and test evidence."""

    rubric = load_python_rubric()
    structure = analyze_code_structure(student_code)

    structure_json = json.dumps(
        structure,
        ensure_ascii=False,
        indent=2,
    )

    test_summary_json = json.dumps(
        test_summary
        if test_summary is not None
        else {"has_test_evidence": False},
        ensure_ascii=False,
        indent=2,
    )

    rubric_json = json.dumps(
        rubric,
        ensure_ascii=False,
        indent=2,
    )

    return f"""
Ты — система автоматизированной оценки Python-кода студентов.

Оцени решение строго по условию задания и предоставленной рубрике.

УСЛОВИЕ ЗАДАНИЯ:
{task_description}

КОД СТУДЕНТА:
```python
{student_code}
```

РЕЗУЛЬТАТЫ ПРОВЕРКИ PYTHON AST:
{structure_json}

Эти результаты получены программно.
Не утверждай, что синтаксис неверен, если syntax_valid = true.
Не утверждай, что функция отсутствует, если has_function = true.
Не утверждай, что в коде отсутствует return, если has_return = true.
Наличие return само по себе не гарантирует правильность решения.

РЕЗУЛЬТАТЫ ФУНКЦИОНАЛЬНЫХ ТЕСТОВ:
{test_summary_json}

Если has_test_evidence = false, результаты тестов отсутствуют.
Не утверждай, что тесты выполнены, если их результатов нет.
Если тесты провалены, учитывай это при оценке correctness.
Успешное прохождение тестов не гарантирует отсутствия всех ошибок.

РУБРИКА ОЦЕНИВАНИЯ:
{rubric_json}

ПРАВИЛА:
1. Оцени все шесть критериев.
2. Соблюдай максимальные баллы каждого критерия.
3. Учитывай только недостатки, обоснованные заданием и рубрикой.
4. Не штрафуй за необязательные улучшения.
5. Не дублируй штрафы за одну и ту же проблему.
6. Если документация не требуется заданием,
   не штрафуй за отсутствие комментариев или docstring.
7. Учитывай граничные случаи только в контексте задания.
8. total_score должен равняться сумме criterion_scores.
9. Не выдумывай результаты выполнения тестов.
10. Если функциональные тесты провалены, обязательно укажи
    проблему с корректностью решения в issues.
    Используй criterion = "correctness".
11. Сравни код студента с условием задания.
    Объясни конкретную логическую ошибку, если она видна из кода.
12. Если задание требует сложения, а код выполняет вычитание,
    укажи именно эту ошибку.
13. Не называй отсутствие docstring ошибкой, если документация
    не является обязательным требованием задания.
14. Не требуй обработки строк, None или других нечисловых типов,
    если условие задания предусматривает только числа.
15. Не снижай баллы за style, complexity, code_quality
    или robustness только из-за ошибки в correctness.
16. Каждое снижение баллов должно иметь конкретное
    обоснование, связанное с условием задания.
17. Не утверждай, что все тесты пройдены,
    если tests_failed больше нуля.
18. Если решение не соответствует заданию,
    объясни это понятным студенту языком.
19. Не придумывай дополнительные требования,
    которых нет в условии задания.
20. Если недостатков по критерию нет,
    выставляй максимальный балл по этому критерию.

ФОРМАТ ОТВЕТА:
Верни один валидный JSON-объект без Markdown и пояснений.

Обязательные поля:
- total_score — сумма всех шести критериев.
- criterion_scores — объект с шестью числовыми оценками:
  correctness, code_quality, style, complexity,
  documentation, robustness.
- issues — массив выявленных проблем.
- feedback — понятная обратная связь на русском языке.

Каждый элемент issues должен содержать:
issue_type, description, criterion, level.

Если тесты провалены, объясни проблему с correctness.
Если документация не требуется, не штрафуй за её отсутствие.
Не копируй примеры оценок.
Не выставляй нули без обоснованных причин.
Не придумывай синтаксические ошибки.
Не штрафуй за необязательную документацию.
""".strip()


def filter_ast_contradictions(
    issues: list[dict[str, Any]],
    structure: dict[str, Any],
) -> list[dict[str, Any]]:
    """Remove model claims contradicting verified AST facts."""

    filtered = []

    for issue in issues:
        issue_type = str(
            issue.get("issue_type", "")
        ).lower()

        description = str(
            issue.get("description", "")
        ).lower()

        if (
            structure["syntax_valid"]
            and issue_type == "syntax_error"
        ):
            continue

        if structure["has_return"] and (
            "не возвращает значение" in description
            or "отсутствует return" in description
        ):
            continue

        if structure["has_function"] and (
            "функция отсутствует" in description
            or "нет функции" in description
        ):
            continue

        filtered.append(issue)

    return filtered


def evaluate_python_code(
    task_description: str,
    student_code: str,
    test_summary: dict[str, Any] | None = None,
) -> AIEvaluationResult:
    """Evaluate student Python code using a local Ollama model."""

    structure = analyze_code_structure(student_code)

    prompt = build_evaluation_prompt(
        task_description,
        student_code,
        test_summary=test_summary,
    )

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
        },
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(
            payload,
            ensure_ascii=False,
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8"
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=OLLAMA_TIMEOUT,
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        model_output = json.loads(
            result["response"]
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error

    except (
        TimeoutError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
    ) as error:
        raise RuntimeError(
            f"Invalid response from Ollama: {error}"
        ) from error

    scores = CriterionScores.model_validate(
        model_output["criterion_scores"]
    )

    model_output["criterion_scores"] = (
        scores.model_dump()
    )

    model_output["total_score"] = scores.total

    model_output["issues"] = filter_ast_contradictions(
        model_output.get("issues", []),
        structure,
    )

    verified_issues = model_output["issues"]

    if verified_issues:
        model_output["feedback"] = (
            "Замечания по результатам предварительного анализа: "
            + " ".join(
                str(issue["description"])
                for issue in verified_issues
            )
        )

    else:
        model_output["feedback"] = (
            "Автоматический анализ не выявил "
            "подтверждённых замечаний. "
            "Правильность решения требует проверки тестами."
        )

    return AIEvaluationResult.model_validate(
        model_output
    )
