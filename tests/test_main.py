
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
