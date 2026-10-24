
"""Analyze submitted Python code with Flake8, Pylint, and Radon."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def analyze_python_style(code: str) -> dict:
    """Analyze Python code style with Flake8."""
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "submission.py"
        file_path.write_text(code, encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "flake8",
                "--format=%(code)s:%(row)d:%(col)d:%(text)s",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    issues = [
        line
        for line in result.stdout.splitlines()
        if line.strip()
    ]

    return {
        "style_valid": result.returncode == 0,
        "issues": issues,
    }


def analyze_python_quality(code: str) -> dict:
    """Analyze Python code quality with Pylint."""
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "submission.py"
        file_path.write_text(code, encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pylint",
                "--output-format=json",
                "--score=n",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

    try:
        messages = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        messages = []

    issues = [
        {
            "line": message.get("line"),
            "column": message.get("column"),
            "type": message.get("type"),
            "message": message.get("message"),
            "symbol": message.get("symbol"),
        }
        for message in messages
    ]

    return {
        "quality_valid": not issues,
        "quality_issues": issues,
    }


def analyze_python_complexity(code: str) -> dict:
    """Analyze Python code complexity with Radon."""
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "submission.py"
        file_path.write_text(code, encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "radon",
                "cc",
                "-s",
                "-j",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    try:
        complexity_data = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        complexity_data = {}

    functions = [
        item
        for items in complexity_data.values()
        for item in items
    ]

    return {
        "complexity": functions,
        "function_count": len(functions),
    }
