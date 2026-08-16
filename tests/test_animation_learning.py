from fastapi.testclient import TestClient

from planificator_hybridus.api import create_app, get_planner, RUNTIME_DIR


def _clear_runtime():
    for name in ("cases.json", "audit.jsonl"):
        path = RUNTIME_DIR / name
        if path.exists():
            path.unlink()
    get_planner.cache_clear()


def test_plan_response_exposes_learning_and_phases():
    _clear_runtime()
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": True,
    }

    with TestClient(create_app()) as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["cbr_memory_before"] == 0
    assert data["cbr_memory_after"] == 1
    assert data["learning_occurred"] is True
    assert data["learned_case_id"]
    assert len(data["reasoning_phases"]) == 6


def test_second_plan_observes_previous_memory():
    _clear_runtime()
    first = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": True,
    }
    second = {
        "robot": {"row": 0, "col": 1},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 65,
        "retain_case": False,
    }

    with TestClient(create_app()) as client:
        client.post("/api/v1/plan", json=first)
        response = client.post("/api/v1/plan", json=second)

    data = response.json()
    assert data["cbr_memory_before"] == 1
    assert data["retrieved_case_id"] is not None
    assert data["similarity"] is not None


def test_web_has_playback_and_learning_controls():
    from planificator_hybridus import api

    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert 'id="play-plan"' in html
    assert 'id="pause-plan"' in html
    assert 'id="restart-plan"' in html
    assert 'id="learning-title"' in html
    assert "function playPlan()" in js
    assert "function renderPlaybackPosition" in js
