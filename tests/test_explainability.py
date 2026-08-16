from pathlib import Path

from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.cbr import CaseRepository
from planificator_hybridus.coordinator import HybridPlannerCoordinator
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.ethics import (
    EthicsSupervisor,
    ExplanationService,
)
from planificator_hybridus.scenario import create_default_scenario


def test_explanation_contains_core_decision_data(tmp_path: Path):
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    planner = HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=model,
        case_repository=CaseRepository(tmp_path / "cases.json"),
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

    assessment = EthicsSupervisor().assess(result)
    report = ExplanationService.build(result, assessment)

    assert report.goal_reached is True
    assert report.plan_actions > 0
    assert report.total_cost > 0
    assert report.total_risk >= 0
    assert report.explanation
