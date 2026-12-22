from fastapi.testclient import TestClient

from cloudops_analytics_engine.api import app

client = TestClient(app)


def test_liveness():

    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analytics_endpoint(sample_payload):

    response = client.post(
        "/v1/analytics",
        json={"records": sample_payload[:2]},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["metrics"]["total_requests"] == 2
    assert data["metrics"]["average_latency"] == 535.0


def test_invalid_analytics_batch(sample_payload):

    response = client.post(
        "/v1/analytics",
        json={"records": sample_payload},
    )

    assert response.status_code == 422
