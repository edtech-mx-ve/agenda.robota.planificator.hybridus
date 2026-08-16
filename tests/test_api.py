from fastapi.testclient import TestClient

from planificator_hybridus.api import create_app, get_planner


def _client():
    get_planner.cache_clear()
    return TestClient(create_app())


def test_health_endpoint():
    with _client() as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == "0.9.10"


def test_dashboard_is_served():
    with _client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Agenda Robota Planificator Hybridus" in response.text
    assert "Configurar planificación" in response.text


def test_plan_endpoint_returns_full_trace():
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": False,
    }

    with _client() as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["goal_reached"] is True
    assert data["actions_count"] > 0
    assert data["plan"]
    assert "preconditions" in data["plan"][0]
    assert "risk_level" in data
    assert "supervision" in data


def test_plan_endpoint_rejects_obstacle_position():
    payload = {
        "robot": {"row": 0, "col": 3},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": False,
    }

    with _client() as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 422


def test_plan_endpoint_validates_battery_range():
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 120,
        "retain_case": False,
    }

    with _client() as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 422
