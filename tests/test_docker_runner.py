
"""Tests for Docker-based Python code execution."""

import subprocess
from unittest.mock import MagicMock, patch

from app.services.docker_runner import run_python_code


@patch("app.services.docker_runner.subprocess.run")
def test_run_python_code_success(mock_run):
    mock_run.return_value = MagicMock(
        returncode=0,
        stdout="2\n",
        stderr="",
    )

    result = run_python_code("print(1 + 1)")

    assert result["exit_code"] == 0
    assert result["stdout"] == "2\n"
    assert result["stderr"] == ""
    assert result["timed_out"] is False


@patch("app.services.docker_runner.subprocess.run")
def test_run_python_code_error(mock_run):
    mock_run.return_value = MagicMock(
        returncode=1,
        stdout="",
        stderr="NameError: name 'x' is not defined",
    )

    result = run_python_code("print(x)")

    assert result["exit_code"] == 1
    assert "NameError" in result["stderr"]
    assert result["timed_out"] is False


@patch("app.services.docker_runner.subprocess.run")
def test_run_python_code_timeout(mock_run):
    mock_run.side_effect = [
        subprocess.TimeoutExpired(cmd="docker", timeout=5),
        MagicMock(returncode=0, stdout="", stderr=""),
    ]

    result = run_python_code("while True: pass")

    assert result["exit_code"] is None
    assert result["timed_out"] is True
    assert result["stderr"] == "Execution timed out."
    assert mock_run.call_count == 2


@patch(
    "app.services.docker_runner.subprocess.run",
    side_effect=OSError("Docker is unavailable"),
)
def test_run_python_code_docker_unavailable(mock_run):
    result = run_python_code("print(1)")

    assert result["exit_code"] is None
    assert result["timed_out"] is False
    assert "Could not start Docker" in result["stderr"]
