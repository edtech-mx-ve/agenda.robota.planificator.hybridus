from pathlib import Path

from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.cbr import CaseRepository
from planificator_hybridus.coordinator import HybridPlannerCoordinator
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.ethical_coordinator import EthicalHybridPlanner
from planificator_hybridus.ethics import AuditLogger
from planificator_hybridus.scenario import create_default_scenario


def test_ethical_planner_returns_explanation_and_audit(tmp_path: Path):
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())

    core = HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=model,
        case_repository=CaseRepository(tmp_path / "cases.json"),
    )

    planner = EthicalHybridPlanner(
        core,
        audit_logger=AuditLogger(tmp_path / "audit.jsonl"),
    )

    result = planner.plan(
        PlanningState(
            robot_position=(0, 0),
            battery=70,
            package_position=(2, 2),
            package_destination=(5, 5),
        ),
        retain_successful_case=False,
    )

    assert result.planning.goal_reached is True
    assert result.explanation.explanation
    assert result.audit is not None
