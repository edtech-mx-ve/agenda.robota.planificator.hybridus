import pytest

from planificator_hybridus.bayesian import (
    BayesianRiskContext,
    BayesianRiskModel,
    Congestion,
    ZoneCondition,
    ZoneEvidence,
)
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.scenario import create_default_scenario
from planificator_hybridus.strips import move


def test_blockage_probability_increases_with_adverse_evidence():
    model = BayesianRiskModel(
        BayesianRiskContext(
            zone_evidence={
                (0, 1): ZoneEvidence(Congestion.LOW, ZoneCondition.GOOD),
                (0, 2): ZoneEvidence(Congestion.HIGH, ZoneCondition.POOR),
            }
        )
    )

    assert model.blockage_probability((0, 2)) > model.blockage_probability((0, 1))


def test_failure_probability_increases_when_battery_is_low_and_carrying():
    model = BayesianRiskModel(BayesianRiskContext(zone_evidence={}))

    nominal = PlanningState(
        robot_position=(0, 0),
        battery=80,
        package_position=(2, 2),
        package_destination=(5, 5),
    )
    critical = PlanningState(
        robot_position=(0, 0),
        battery=10,
        package_position=None,
        package_destination=(5, 5),
        carrying=True,
    )

    assert (
        model.movement_failure_probability(critical)
        > model.movement_failure_probability(nominal)
    )


def test_transition_risk_is_probability():
    scenario = create_default_scenario()
    model = BayesianRiskModel(BayesianRiskContext(zone_evidence={}))
    state = PlanningState(
        robot_position=(0, 0),
        battery=80,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    transition = move(state, (0, 1), scenario)
    estimate = model.estimate_transition(transition)

    assert 0.0 <= estimate.combined_risk <= 1.0
    assert estimate.combined_risk > 0.0
