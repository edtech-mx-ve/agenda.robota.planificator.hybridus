from pathlib import Path

from fastapi.testclient import TestClient

from planificator_hybridus.api import create_app, get_planner
from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.coordinator import HybridPlannerCoordinator
from planificator_hybridus.cbr import CaseRepository
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.route_analysis import explain_route_choice
from planificator_hybridus.scenario import create_default_scenario


def test_default_scenario_explains_avoidance_of_d4_e4(tmp_path: Path):
    scenario = create_default_scenario()
    risk_model = BayesianRiskModel(create_default_risk_context())
    planner = HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=risk_model,
        case_repository=CaseRepository(tmp_path / "cases.json"),
        risk_weight=5.0,
    )
    state = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = planner.plan(state, retain_successful_case=False)
    explanation = explain_route_choice(
        initial_state=state,
        selected_plan=result.plan,
        scenario=scenario,
        risk_model=risk_model,
        risk_weight=5.0,
    )

    assert explanation.differs is True
    assert (3, 3) in explanation.baseline.move_cells  # D4
    assert (4, 3) in explanation.baseline.move_cells  # E4
    assert (3, 3) not in explanation.selected.move_cells
    assert explanation.selected.total_risk < explanation.baseline.total_risk
    assert explanation.selected.risk_adjusted_cost < explanation.baseline.risk_adjusted_cost
    assert (3, 3) in explanation.avoided_high_risk_cells


def test_api_exposes_route_comparison_and_transition_risk():
    get_planner.cache_clear()
    payload = {
        "robot": {"row": 0, "col": 0},
        "package": {"row": 2, "col": 2},
        "destination": {"row": 5, "col": 5},
        "battery": 70,
        "retain_case": False,
    }

    with TestClient(create_app()) as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["route_differs_from_shortest"] is True
    assert data["selected_risk"] < data["shortest_risk"]
    assert data["selected_adjusted_cost"] < data["shortest_adjusted_cost"]
    assert data["avoided_high_risk_cells"]
    assert "transition_risk" in data["plan"][0]


def test_help_is_inside_main_and_responsive_container():
    from planificator_hybridus import api

    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    main_start = html.index("<main")
    main_end = html.index("</main>")
    help_index = html.index('class="panel help-panel"')

    assert main_start < help_index < main_end
