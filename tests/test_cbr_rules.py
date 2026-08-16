from pathlib import Path

from planificator_hybridus.cbr import (
    CBRReasoner,
    CaseQuery,
    CaseRepository,
    PlanningCase,
)
from planificator_hybridus.cbr_rules import CBRRuleCoordinator
from planificator_hybridus.rules import create_default_rule_engine
from planificator_hybridus.scenario import create_default_scenario


def _stored_case(scenario, *, risk=0.2):
    return PlanningCase(
        case_id="C-HYBRID",
        robot_start=(0, 0),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=70,
        obstacles=scenario.obstacles,
        action_types=("move", "pick_up", "move", "deliver"),
        total_cost=12.0,
        total_risk=risk,
        success=True,
    )


def test_coordinator_accepts_similar_case(tmp_path: Path):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_stored_case(scenario))
    coordinator = CBRRuleCoordinator(
        CBRReasoner(repo),
        create_default_rule_engine(),
    )

    query = CaseQuery(
        robot_start=(0, 1),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=65,
        obstacles=scenario.obstacles,
    )

    result = coordinator.evaluate(query, scenario)

    assert result.guidance_available is True
    assert result.rules is not None
    assert result.rules.rejected is False


def test_coordinator_requires_adaptation_for_critical_battery(
    tmp_path: Path,
):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_stored_case(scenario))
    coordinator = CBRRuleCoordinator(
        CBRReasoner(repo),
        create_default_rule_engine(),
    )

    query = CaseQuery(
        robot_start=(0, 1),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=10,
        obstacles=scenario.obstacles,
    )

    result = coordinator.evaluate(query, scenario)

    assert result.guidance_available is True
    assert result.rules is not None
    assert result.rules.requires_adaptation is True


def test_coordinator_rejects_high_risk_historical_case(tmp_path: Path):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    repo.append(_stored_case(scenario, risk=2.0))
    coordinator = CBRRuleCoordinator(
        CBRReasoner(repo),
        create_default_rule_engine(),
    )

    query = CaseQuery(
        robot_start=(0, 0),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=70,
        obstacles=scenario.obstacles,
    )

    result = coordinator.evaluate(query, scenario)

    assert result.guidance_available is False
    assert result.rules is not None
    assert result.rules.rejected is True


def test_coordinator_handles_empty_case_base(tmp_path: Path):
    scenario = create_default_scenario()
    repo = CaseRepository(tmp_path / "cases.json")
    coordinator = CBRRuleCoordinator(
        CBRReasoner(repo),
        create_default_rule_engine(),
    )

    query = CaseQuery(
        robot_start=(0, 0),
        package_start=(2, 2),
        package_destination=(5, 5),
        battery=70,
        obstacles=scenario.obstacles,
    )

    result = coordinator.evaluate(query, scenario)

    assert result.guidance_available is False
    assert result.retrieved is None
