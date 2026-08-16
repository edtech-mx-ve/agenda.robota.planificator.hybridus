"""Demostración Sprint 6: coordinador híbrido completo."""

from __future__ import annotations

import logging
from pathlib import Path
import tempfile

from .bayesian import BayesianRiskModel, create_default_risk_context
from .cbr import CaseRepository
from .coordinator import HybridPlannerCoordinator
from .domain import PlanningState
from .scenario import create_default_scenario


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _print_plan(result) -> None:
    for index, step in enumerate(result.plan, start=1):
        logger.info(
            "%02d | %-8s | %s -> %s",
            index,
            step.action.action_type.value,
            step.before.robot_position,
            step.after.robot_position,
        )


def main() -> None:
    """Ejecuta dos planificaciones para mostrar aprendizaje experiencial."""
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())

    with tempfile.TemporaryDirectory() as tmp:
        repository = CaseRepository(Path(tmp) / "cases.json")

        coordinator = HybridPlannerCoordinator(
            scenario=scenario,
            risk_model=model,
            case_repository=repository,
            risk_weight=5.0,
            reuse_threshold=0.70,
        )

        first_problem = PlanningState(
            robot_position=(0, 0),
            battery=70,
            package_position=(2, 2),
            package_destination=(5, 5),
        )

        first = coordinator.plan(
            first_problem,
            retained_case_id="CASE-HYBRID-001",
        )

        logger.info("=== EJECUCIÓN 1: SIN EXPERIENCIA PREVIA ===")
        logger.info("Caso recuperado: %s", first.trace.retrieved_case_id)
        logger.info("Guía CBR disponible: %s", first.trace.guidance_available)
        logger.info("Mensaje: %s", first.trace.knowledge_message)
        logger.info("Acciones: %d", first.metrics.actions_count)
        logger.info("Costo total: %.3f", first.metrics.total_cost)
        logger.info("Riesgo total: %.3f", first.metrics.total_risk)
        logger.info("Estados expandidos: %d", first.metrics.expanded_states)
        logger.info("Estados generados: %d", first.metrics.generated_states)
        logger.info("Caso retenido: %s", first.trace.retained_case_id)
        logger.info("Meta alcanzada: %s", first.goal_reached)

        second_problem = PlanningState(
            robot_position=(0, 1),
            battery=65,
            package_position=(2, 2),
            package_destination=(5, 5),
        )

        second = coordinator.plan(
            second_problem,
            retained_case_id="CASE-HYBRID-002",
        )

        logger.info("=== EJECUCIÓN 2: CON EXPERIENCIA CBR ===")
        logger.info("Caso recuperado: %s", second.trace.retrieved_case_id)
        logger.info(
            "Similitud: %.3f",
            second.trace.similarity if second.trace.similarity is not None else 0.0,
        )
        logger.info("Guía CBR disponible: %s", second.trace.guidance_available)
        logger.info("Severidad reglas: %s", second.trace.rule_severity)
        logger.info(
            "Reglas activadas: %s",
            second.trace.activated_rules or ("ninguna",),
        )
        logger.info("Mensaje: %s", second.trace.knowledge_message)
        logger.info("Acciones: %d", second.metrics.actions_count)
        logger.info("Costo total: %.3f", second.metrics.total_cost)
        logger.info("Riesgo total: %.3f", second.metrics.total_risk)
        logger.info("Estados expandidos: %d", second.metrics.expanded_states)
        logger.info("Estados generados: %d", second.metrics.generated_states)
        logger.info("Caso retenido: %s", second.trace.retained_case_id)
        logger.info("Meta alcanzada: %s", second.goal_reached)

        logger.info("=== PLAN FINAL SEGUNDA EJECUCIÓN ===")
        _print_plan(second)


if __name__ == "__main__":
    main()
