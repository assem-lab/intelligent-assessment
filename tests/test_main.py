
"""Tests for the Intelligent Assessment System API."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_preview_valid_python_code():
    response = client.post(
        "/api/v1/submissions/preview",
        json={"code": "def add(a, b): return a + b", "language": "python"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "received"
    assert response.json()["syntax_valid"] is True


def test_preview_invalid_python_code():
    response = client.post(
        "/api/v1/submissions/preview",
        json={"code": "def add(:", "language": "python"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert response.json()["syntax_valid"] is False
    assert response.json()["error"] is not None


def test_preview_unsupported_language():
    response = client.post(
        "/api/v1/submissions/preview",
        json={"code": "console.log('Hello')", "language": "javascript"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "unsupported"
    assert response.json()["message"] == "Currently, only Python is supported."


@patch("app.api.routes.run_python_code")
def test_assess_valid_python_code(mock_run):
    mock_run.return_value = {
        "exit_code": 0,
        "stdout": "5\n",
        "stderr": "",
        "timed_out": False,
    }

    response = client.post(
        "/api/v1/submissions/assess",
        json={
            "code": "def add(a, b):\n    return a + b\n\nprint(add(2, 3))",
            "language": "python",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "completed"
    assert data["syntax"]["syntax_valid"] is True
    assert data["execution"]["exit_code"] == 0
    assert data["execution"]["stdout"] == "5\n"
    assert "style" in data
    assert "quality" in data
    assert "complexity" in data
    mock_run.assert_called_once()


@patch("app.api.routes.run_python_code")
def test_assess_invalid_python_syntax(mock_run):
    response = client.post(
        "/api/v1/submissions/assess",
        json={"code": "def add(:", "language": "python"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "failed"
    assert data["syntax"]["syntax_valid"] is False
    assert data["execution"] is None
    mock_run.assert_not_called()


def test_assess_unsupported_language():
    response = client.post(
        "/api/v1/submissions/assess",
        json={
            "code": "console.log('Hello')",
            "language": "javascript",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Currently, only Python is supported."


@patch("app.api.routes.run_python_code")
def test_assess_execution_error(mock_run):
    mock_run.return_value = {
        "exit_code": 1,
        "stdout": "",
        "stderr": "NameError: name 'unknown_variable' is not defined",
        "timed_out": False,
    }

    response = client.post(
        "/api/v1/submissions/assess",
        json={
            "code": "print(unknown_variable)",
            "language": "python",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "failed"
    assert data["syntax"]["syntax_valid"] is True
    assert data["execution"]["exit_code"] == 1
    assert "NameError" in data["execution"]["stderr"]
    mock_run.assert_called_once()
