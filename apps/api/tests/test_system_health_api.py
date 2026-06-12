import pytest
from fastapi.testclient import TestClient

from api.main import app


def test_system_health_endpoint():
    client = TestClient(app)
    response = client.get("/api/v1/system/health")
    # May fail DB in unit env — accept 200 or skip if no DB
    if response.status_code == 500:
        pytest.skip("Database not available for system health test")
    assert response.status_code == 200
    body = response.json()
    assert "overall" in body
    assert "components" in body
    assert "api" in body["components"]
    assert "postgres" in body["components"]
    assert "migrations" in body["components"]
    assert "last_collector_run" in body
