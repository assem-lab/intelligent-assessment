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
