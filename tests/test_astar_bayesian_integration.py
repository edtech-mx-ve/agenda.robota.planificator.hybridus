from planificator_hybridus.astar import astar_plan
from planificator_hybridus.bayesian import (
    BayesianRiskContext,
    BayesianRiskModel,
    Congestion,
    ZoneCondition,
    ZoneEvidence,
)
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.heuristics import logistics_heuristic
from planificator_hybridus.risk import RiskAwareCost
from planificator_hybridus.scenario import WarehouseScenario


def test_astar_can_avoid_high_risk_short_corridor():
    scenario = WarehouseScenario(
        rows=3,
        cols=4,
        obstacles=frozenset(),
        recharge_station=(2, 0),
    )
    initial = PlanningState(
        robot_position=(0, 0),
        battery=90,
        package_position=(0, 1),
        package_destination=(0, 3),
    )

    # El corredor directo (0,2) es muy riesgoso.
    model = BayesianRiskModel(
        BayesianRiskContext(
            zone_evidence={
                (0, 2): ZoneEvidence(
                    Congestion.HIGH,
                    ZoneCondition.POOR,
                )
            }
        )
    )

    baseline = astar_plan(initial, scenario, logistics_heuristic)
    risk_aware = astar_plan(
        initial,
        scenario,
        logistics_heuristic,
        transition_cost=RiskAwareCost(model, risk_weight=10.0),
    )

    baseline_positions = [
        step.after.robot_position for step in baseline.plan
    ]
    risk_positions = [
        step.after.robot_position for step in risk_aware.plan
    ]

    assert (0, 2) in baseline_positions
    assert (0, 2) not in risk_positions
    assert risk_aware.final_state.delivered is True
