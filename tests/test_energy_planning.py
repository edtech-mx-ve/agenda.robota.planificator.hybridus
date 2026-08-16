import pytest
from fastapi.testclient import TestClient

from planificator_hybridus.api import create_app, get_planner
from planificator_hybridus.astar import astar_plan
from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.domain import ActionType, PlanningState
from planificator_hybridus.energy import (
    EnergyInfeasibleError,
    assess_initial_energy,
)
from planificator_hybridus.heuristics import logistics_heuristic
from planificator_hybridus.risk import RiskAwareCost
from planificator_hybridus.scenario import create_default_scenario


def test_recharge_is_inserted_when_station_is_reachable_and_needed():
    scenario = create_default_scenario()
    state = PlanningState(
        robot_position=(5, 5),       # F6
        battery=5,
        package_position=(1, 3),     # B4
        package_destination=(0, 0),  # A1
    )
    model = BayesianRiskModel(create_default_risk_context())

    assessment = assess_initial_energy(state, scenario)
    result = astar_plan(
        state,
        scenario,
        logistics_heuristic,
        transition_cost=RiskAwareCost(model, risk_weight=5.0),
    )

    actions = [step.action.action_type for step in result.plan]

    assert assessment.recharge_needed is True
    assert assessment.recharge_reachable is True
    assert ActionType.RECHARGE in actions
    recharge_index = actions.index(ActionType.RECHARGE)
    assert result.plan[recharge_index].before.robot_position == (5, 0)
    assert result.plan[recharge_index].after.battery == 100
    assert result.final_state.delivered is True


def test_battery_one_from_f6_is_explicitly_infeasible():
    scenario = create_default_scenario()
    state = PlanningState(
        robot_position=(5, 5),
        battery=1,
        package_position=(1, 3),
        package_destination=(0, 0),
    )

    with pytest.raises(EnergyInfeasibleError) as exc_info:
        assess_initial_energy(state, scenario)

    message = str(exc_info.value)
    assert "batería disponible=1" in message
    assert "estación de recarga=a 5 movimientos" in message


def test_api_exposes_energy_and_recharge_information():
    get_planner.cache_clear()
    payload = {
        "robot": {"row": 5, "col": 5},
        "package": {"row": 1, "col": 3},
        "destination": {"row": 0, "col": 0},
        "battery": 5,
        "retain_case": False,
    }

    with TestClient(create_app()) as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["recharge_needed"] is True
    assert data["recharge_reachable"] is True
    assert data["recharge_used"] is True
    assert data["recharge_count"] >= 1
    assert any(step["action"] == "recharge" for step in data["plan"])


def test_api_returns_422_for_energy_infeasible_scenario():
    get_planner.cache_clear()
    payload = {
        "robot": {"row": 5, "col": 5},
        "package": {"row": 1, "col": 3},
        "destination": {"row": 0, "col": 0},
        "battery": 1,
        "retain_case": False,
    }

    with TestClient(create_app()) as client:
        response = client.post("/api/v1/plan", json=payload)

    assert response.status_code == 422
    assert "Plan energéticamente inviable" in response.json()["detail"]


def test_frontend_resets_grid_after_failed_plan():
    from planificator_hybridus import api

    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert "function resetFailedPlanView" in js
    assert "drawGrid();" in js
    assert "resetFailedPlanView(error.message)" in js
