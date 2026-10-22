from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_valid_python_code():
    response = client.post(
        "/api/v1/submissions/preview",
        json={
            "code": "def add(a, b):\n    return a + b\n",
            "language": "python",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "received"
    assert response.json()["syntax_valid"] is True


def test_invalid_python_code():
    response = client.post(
        "/api/v1/submissions/preview",
        json={
            "code": "def add(:",
            "language": "python",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert response.json()["syntax_valid"] is False