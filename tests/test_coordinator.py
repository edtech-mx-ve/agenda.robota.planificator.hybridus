from pathlib import Path

from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.cbr import CaseRepository
from planificator_hybridus.coordinator import HybridPlannerCoordinator
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.scenario import create_default_scenario


def _coordinator(tmp_path: Path) -> HybridPlannerCoordinator:
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    repo = CaseRepository(tmp_path / "cases.json")
    return HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=model,
        case_repository=repo,
    )


def test_hybrid_coordinator_reaches_goal_and_retains_case(tmp_path: Path):
    coordinator = _coordinator(tmp_path)

    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = coordinator.plan(
        initial,
        retained_case_id="CASE-TEST-001",
    )

    assert result.goal_reached is True
    assert result.metrics.actions_count > 0
    assert result.metrics.total_risk >= 0
    assert result.trace.retained_case_id == "CASE-TEST-001"


def test_second_run_recovers_previous_case(tmp_path: Path):
    coordinator = _coordinator(tmp_path)

    first = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )
    coordinator.plan(
        first,
        retained_case_id="CASE-TEST-001",
    )

    second = PlanningState(
        robot_position=(0, 1),
        battery=65,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = coordinator.plan(
        second,
        retained_case_id="CASE-TEST-002",
    )

    assert result.goal_reached is True
    assert result.trace.retrieved_case_id == "CASE-TEST-001"
    assert result.trace.similarity is not None
    assert result.trace.similarity > 0.7
    assert result.trace.guidance_available is True


def test_low_battery_activates_rule_trace(tmp_path: Path):
    coordinator = _coordinator(tmp_path)

    historical = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )
    coordinator.plan(
        historical,
        retained_case_id="CASE-TEST-001",
    )

    current = PlanningState(
        robot_position=(0, 1),
        battery=10,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = coordinator.plan(
        current,
        retain_successful_case=False,
    )

    assert result.goal_reached is True
    assert "R02_CRITICAL_BATTERY" in result.trace.activated_rules
    assert result.trace.rule_severity == "ADAPT"


def test_retention_can_be_disabled(tmp_path: Path):
    coordinator = _coordinator(tmp_path)

    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = coordinator.plan(
        initial,
        retain_successful_case=False,
    )

    assert result.goal_reached is True
    assert result.trace.retained_case_id is None


def test_metrics_are_consistent(tmp_path: Path):
    coordinator = _coordinator(tmp_path)

    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = coordinator.plan(
        initial,
        retain_successful_case=False,
    )

    assert result.metrics.actions_count == len(result.plan)
    assert result.metrics.total_cost > 0
    assert result.metrics.expanded_states > 0
    assert result.metrics.generated_states >= result.metrics.expanded_states
