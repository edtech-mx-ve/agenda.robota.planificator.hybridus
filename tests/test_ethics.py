from pathlib import Path

import pytest

from planificator_hybridus.bayesian import (
    BayesianRiskModel,
    create_default_risk_context,
)
from planificator_hybridus.cbr import CaseRepository
from planificator_hybridus.coordinator import HybridPlannerCoordinator
from planificator_hybridus.domain import PlanningState
from planificator_hybridus.ethics import (
    AuditLogger,
    EthicsPolicy,
    EthicsSupervisor,
    RiskLevel,
    SupervisionDecision,
)
from planificator_hybridus.scenario import create_default_scenario


def _result(tmp_path: Path, battery=70):
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    planner = HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=model,
        case_repository=CaseRepository(tmp_path / "cases.json"),
    )
    return planner.plan(
        PlanningState(
            robot_position=(0, 0),
            battery=battery,
            package_position=(2, 2),
            package_destination=(5, 5),
        ),
        retain_successful_case=False,
    )


def test_ethics_policy_validates_threshold_order():
    with pytest.raises(ValueError):
        EthicsPolicy(
            moderate_threshold=0.9,
            high_threshold=0.8,
            critical_threshold=1.2,
        )


def test_supervisor_classifies_default_plan(tmp_path: Path):
    result = _result(tmp_path)
    assessment = EthicsSupervisor().assess(result)

    assert assessment.risk_level in {
        RiskLevel.MODERATE,
        RiskLevel.HIGH,
        RiskLevel.LOW,
    }
    assert assessment.supervision in {
        SupervisionDecision.AUTO_APPROVED,
        SupervisionDecision.WARNING,
        SupervisionDecision.HUMAN_REVIEW_REQUIRED,
    }


def test_audit_logger_roundtrip(tmp_path: Path):
    result = _result(tmp_path)
    supervisor = EthicsSupervisor()
    assessment = supervisor.assess(result)

    logger = AuditLogger(tmp_path / "audit.jsonl")
    record = logger.append(result, assessment)
    loaded = logger.load()

    assert len(loaded) == 1
    assert loaded[0].total_cost == record.total_cost
    assert loaded[0].risk_level == record.risk_level
