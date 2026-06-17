import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "DealSourcer API" in response.json()["name"]


def test_unauthorized_access():
    response = client.get("/api/v1/deals/packs")
    assert response.status_code == 401


def test_docs_available():
    response = client.get("/docs")
    assert response.status_code == 200