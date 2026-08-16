import pytest

from planificator_hybridus.bayesian import (
    BayesianRiskContext,
    BayesianRiskModel,
    Congestion,
    ZoneCondition,
    ZoneEvidence,
)
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.risk import RiskAwareCost
from planificator_hybridus.scenario import create_default_scenario
from planificator_hybridus.strips import move


def test_risk_aware_cost_penalizes_risky_zone():
    scenario = create_default_scenario()
    context = BayesianRiskContext(
        zone_evidence={
            (0, 1): ZoneEvidence(Congestion.HIGH, ZoneCondition.POOR),
            (1, 0): ZoneEvidence(Congestion.LOW, ZoneCondition.GOOD),
        }
    )
    model = BayesianRiskModel(context)
    cost = RiskAwareCost(model, risk_weight=5.0)

    state = PlanningState(
        robot_position=(0, 0),
        battery=80,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    risky = move(state, (0, 1), scenario)
    safer = move(state, (1, 0), scenario)

    assert cost(risky) > cost(safer)


def test_negative_risk_weight_is_rejected():
    model = BayesianRiskModel(BayesianRiskContext(zone_evidence={}))

    with pytest.raises(ValueError):
        RiskAwareCost(model=model, risk_weight=-1.0)
