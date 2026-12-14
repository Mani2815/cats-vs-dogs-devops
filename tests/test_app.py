import sys

import pytest

from app import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Create an isolated Flask test client backed by a temporary SQLite database."""
    monkeypatch.setenv("DB_USERNAME", "super_secret_exam_user")
    monkeypatch.setenv("DB_PASSWORD", "super_secret_exam_password")

    db_file = tmp_path / "test_votes.db"
    flask_app = create_app(
        {
            "TESTING": True,
            "VOTE_DB_PATH": str(db_file),
            "APP_NAME": "Cats vs Dogs Test",
            "APP_ENV": "testing",
            "APP_VERSION": "v1-test",
            "IMAGE_VERSION": "v1-test",
            "APP_THEME": "ocean",
        }
    )
    with flask_app.test_client() as test_client:
        yield test_client


def test_homepage_availability(client):
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "Cats vs Dogs Test" in body
    assert "Team Cats" in body
    assert "Team Dogs" in body
    assert 'data-theme="ocean"' in body


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "healthy"
    assert data["storage"] == "ok"
    assert data["environment"] == "testing"


def test_ready_endpoint(client):
    resp = client.get("/ready")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ready"
    assert data["votes_loaded"] is True


def test_version_endpoint(client):
    resp = client.get("/version")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["version"] == "v1-test"
    assert data["environment"] == "testing"
    assert data["theme"] == "ocean"
    assert "hostname" in data


def test_cat_voting(client):
    resp = client.post("/vote", json={"choice": "cats"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["voted_for"] == "cats"
    assert data["cats"] == 1
    assert data["dogs"] == 0
    assert data["total"] == 1
    assert data["cats_percentage"] == 100.0


def test_dog_voting(client):
    resp = client.post("/vote", json={"choice": "dogs"})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["voted_for"] == "dogs"
    assert data["cats"] == 0
    assert data["dogs"] == 1
    assert data["total"] == 1
    assert data["dogs_percentage"] == 100.0


@pytest.mark.parametrize(
    "payload",
    [
        {"choice": "birds"},
        {"choice": ""},
        {"choice": 123},
        {},
    ],
)
def test_invalid_voting_input(client, payload):
    resp = client.post("/vote", json=payload)
    assert resp.status_code == 400
    data = resp.get_json()
    assert "error" in data


def test_voting_results(client):
    client.post("/vote", json={"choice": "cat"})
    client.post("/vote", json={"choice": "cats"})
    client.post("/vote", data={"choice": "dog"})

    resp = client.get("/results")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["cats"] == 2
    assert data["dogs"] == 1
    assert data["total"] == 3
    assert data["cats_percentage"] == 66.7
    assert data["dogs_percentage"] == 33.3


def test_prometheus_metrics_endpoint(client):
    client.get("/health")
    client.post("/vote", json={"choice": "cats"})
    client.post("/vote", json={"choice": "invalid"})

    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert "http_errors_total" in body
    assert "votes_total" in body
    assert "app_up 1.0" in body
    assert "app_process_memory_bytes" in body
    assert "app_process_cpu_seconds_total" in body
    if sys.platform.startswith("linux"):
        assert "process_resident_memory_bytes" in body
        assert "process_cpu_seconds_total" in body


def test_secrets_never_exposed_in_responses(client):
    for path in ("/", "/results", "/health", "/ready", "/version", "/metrics"):
        resp = client.get(path)
        body = resp.get_data(as_text=True)
        assert "super_secret_exam_user" not in body
        assert "super_secret_exam_password" not in body
