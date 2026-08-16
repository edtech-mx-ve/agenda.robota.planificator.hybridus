from pathlib import Path

import pytest

from planificator_hybridus.astar import astar_plan
from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.cbr import (
    CBRReasoner,
    CaseQuery,
    CaseRepository,
    PlanningCase,
    RetrievedCase,
    build_query,
)
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.heuristics import logistics_heuristic
from planificator_hybridus.risk import RiskAwareCost
from planificator_hybridus.scenario import create_default_scenario


def _stored_case(scenario):
    return PlanningCase(
        case_id="C-EXACT",
        robot_start=(0, 0),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=70,
        obstacles=scenario.obstacles,
        action_types=("move", "pick_up", "move", "deliver"),
        total_cost=12.0,
        total_risk=0.5,
        success=True,
    )


def test_retrieve_returns_most_similar_case(tmp_path: Path):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_stored_case(scenario))
    repo.append(
        PlanningCase(
            case_id="C-FAR",
            robot_start=(5, 5),
            package_start=(0, 0),
            package_destination=(0, 1),
            battery=10,
            obstacles=frozenset(),
            action_types=("move",),
            total_cost=1.0,
            total_risk=0.1,
            success=True,
        )
    )

    reasoner = CBRReasoner(repo)
    query = CaseQuery(
        robot_start=(0, 1),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=65,
        obstacles=scenario.obstacles,
    )

    result = reasoner.retrieve(query, scenario, top_k=1)

    assert result[0].case.case_id == "C-EXACT"


def test_reuse_flags_low_similarity(tmp_path: Path):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    reasoner = CBRReasoner(repo, reuse_threshold=0.8)

    retrieved = RetrievedCase(
        case=_stored_case(scenario),
        similarity=0.5,
    )
    query = CaseQuery(
        robot_start=(5, 5),
        package_start=(0, 0),
        package_destination=(0, 1),
        battery=5,
        obstacles=frozenset(),
    )

    assessment = reasoner.reuse(retrieved, query, scenario)

    assert assessment.reusable is False
    assert assessment.reasons


def test_revise_rejects_failed_plan(tmp_path: Path):
    repo = CaseRepository(tmp_path / "cases.json")
    reasoner = CBRReasoner(repo)

    approved, notes = reasoner.revise(
        plan_success=False,
        total_cost=10.0,
        total_risk=0.2,
    )

    assert approved is False
    assert notes


def test_retain_and_retrieve_real_plan(tmp_path: Path):
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    risk_cost = RiskAwareCost(model=model, risk_weight=5.0)
    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = astar_plan(
        initial,
        scenario,
        logistics_heuristic,
        transition_cost=risk_cost,
    )
    total_risk = sum(
        model.estimate_transition(step).combined_risk
        for step in result.plan
    )

    repo = CaseRepository(tmp_path / "cases.json")
    reasoner = CBRReasoner(repo)

    retained = reasoner.retain(
        initial_state=initial,
        scenario=scenario,
        plan=result.plan,
        total_cost=result.total_cost,
        total_risk=total_risk,
        success=True,
        case_id="C-REAL",
    )

    retrieved = reasoner.retrieve(
        build_query(initial, scenario),
        scenario,
        top_k=1,
    )

    assert retained.case_id == "C-REAL"
    assert retrieved[0].case.case_id == "C-REAL"
    assert retrieved[0].similarity == 1.0


def test_retain_rejects_failed_experience(tmp_path: Path):
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )
    repo = CaseRepository(tmp_path / "cases.json")
    reasoner = CBRReasoner(repo)

    with pytest.raises(ValueError):
        reasoner.retain(
            initial_state=initial,
            scenario=scenario,
            plan=(),
            total_cost=0.0,
            total_risk=0.0,
            success=False,
            case_id="C-FAILED",
        )
