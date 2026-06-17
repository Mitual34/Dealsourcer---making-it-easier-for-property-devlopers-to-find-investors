import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_info():
    response = client.get("/api")
    assert response.status_code == 200
    assert "DealSourcer API" in response.json()["name"]


def test_frontend_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "DEALSOURCER" in response.text.upper()


def test_unauthorized_access():
    response = client.get("/api/v1/deals/packs")
    assert response.status_code == 401


def test_docs_available():
    response = client.get("/docs")
    assert response.status_code == 200