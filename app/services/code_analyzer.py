"""Analyze submitted Python code with Flake8."""

import subprocess
import sys
import tempfile
from pathlib import Path


def analyze_python_style(code: str) -> dict:
    """Analyze Python code style and return detected issues."""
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