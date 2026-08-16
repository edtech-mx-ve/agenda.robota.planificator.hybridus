from pathlib import Path

from fastapi.testclient import TestClient

from planificator_hybridus.api import (
    CBR_CASES_PATH,
    RUNTIME_DIR,
    create_app,
    get_planner,
)
from planificator_hybridus.cbr import SimilarityWeights


def _clear_runtime() -> None:
    for name in ("cases.json", "audit.jsonl"):
        path = RUNTIME_DIR / name
        if path.exists():
            path.unlink()
    get_planner.cache_clear()


def test_similarity_weights_are_the_real_cbr_defaults():
    weights = SimilarityWeights()

    assert weights.robot_start == 0.15
    assert weights.package_start == 0.25
    assert weights.destination == 0.30
    assert weights.battery == 0.10
    assert weights.obstacles == 0.20
    assert sum((
        weights.robot_start,
        weights.package_start,
        weights.destination,
        weights.battery,
        weights.obstacles,
    )) == 1.0


def test_cases_endpoint_lists_retained_case_and_configuration():
    _clear_runtime()
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": True,
    }

    with TestClient(create_app()) as client:
        plan_response = client.post("/api/v1/plan", json=payload)
        memory_response = client.get("/api/v1/cases")

    assert plan_response.status_code == 200
    assert memory_response.status_code == 200

    memory = memory_response.json()
    assert memory["count"] == 1
    assert memory["persistence"] == "data/runtime/cases.json"
    assert memory["reuse_threshold"] == 0.70
    assert memory["weights"] == {
        "robot_start": 0.15,
        "package_start": 0.25,
        "destination": 0.30,
        "battery": 0.10,
        "obstacles": 0.20,
    }
    assert memory["cases"][0]["case_id"].startswith("CASE-")
    assert CBR_CASES_PATH.exists()


def test_case_detail_endpoint():
    _clear_runtime()
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": True,
    }

    with TestClient(create_app()) as client:
        plan = client.post("/api/v1/plan", json=payload).json()
        case_id = plan["learned_case_id"]
        detail = client.get(f"/api/v1/cases/{case_id}")

    assert detail.status_code == 200
    assert detail.json()["case_id"] == case_id


def test_execution_module_is_before_results_and_after_warehouse():
    from planificator_hybridus import api

    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    warehouse = html.index('id="map-title"')
    execution = html.index('class="panel animation-panel execution-module"')
    results = html.index('id="results-title"')

    assert warehouse < execution < results


def test_help_documents_case_generation_weights_and_threshold():
    from planificator_hybridus import api

    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "CASE-XXXXXXXX" in html
    assert "data/runtime/cases.json" in html
    assert "<td>0.15</td>" in html
    assert "<td>0.25</td>" in html
    assert "<td>0.30</td>" in html
    assert "<td>0.10</td>" in html
    assert "<td>0.20</td>" in html
    assert "0.70" in html
    assert "Σ w<sub>j</sub> · s<sub>j</sub>" in html
