"""Demostración Sprint 7: ética, explicabilidad y supervisión."""

from __future__ import annotations

import logging
from pathlib import Path
import tempfile

from .bayesian import BayesianRiskModel, create_default_risk_context
from .cbr import CaseRepository
from .coordinator import HybridPlannerCoordinator
from .domain import PlanningState
from .ethical_coordinator import EthicalHybridPlanner
from .ethics import AuditLogger, EthicsPolicy, EthicsSupervisor
from .scenario import create_default_scenario


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _show(result) -> None:
    report = result.explanation
    logger.info("Meta alcanzada: %s", report.goal_reached)
    logger.info("Acciones: %d", report.plan_actions)
    logger.info("Costo total: %.3f", report.total_cost)
    logger.info("Riesgo total: %.3f", report.total_risk)
    logger.info("Nivel de riesgo: %s", report.risk_level)
    logger.info("Supervisión: %s", report.supervision)
    logger.info("Caso CBR: %s", report.retrieved_case_id)
    logger.info("Reglas: %s", report.activated_rules or ("ninguna",))
    for line in report.explanation:
        logger.info("EXPLAIN | %s", line)


def main() -> None:
    """Ejecuta el planificador con auditoría y política ética."""
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        planner = HybridPlannerCoordinator(
            scenario=scenario,
            risk_model=model,
            case_repository=CaseRepository(tmp_path / "cases.json"),
            risk_weight=5.0,
        )

        ethical = EthicalHybridPlanner(
            planner,
            supervisor=EthicsSupervisor(
                EthicsPolicy(
                    moderate_threshold=0.50,
                    high_threshold=0.90,
                    critical_threshold=1.20,
                )
            ),
            audit_logger=AuditLogger(tmp_path / "audit.jsonl"),
        )

        first = ethical.plan(
            PlanningState(
                robot_position=(0, 0),
                battery=70,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
            retained_case_id="CASE-ETHICS-001",
        )

        logger.info("=== PLANIFICACIÓN ÉTICA 1 ===")
        _show(first)

        second = ethical.plan(
            PlanningState(
                robot_position=(0, 1),
                battery=10,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
            retain_successful_case=False,
        )

        logger.info("=== PLANIFICACIÓN ÉTICA 2: BATERÍA CRÍTICA ===")
        _show(second)

        logger.info("Registros de auditoría: %d", len(
            AuditLogger(tmp_path / "audit.jsonl").load()
        ))


if __name__ == "__main__":
    main()
