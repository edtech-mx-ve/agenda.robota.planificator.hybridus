"""Demostración Sprint 3: STRIPS + A* + heurística + red bayesiana."""

from __future__ import annotations

import logging

from .astar import astar_plan
from .bayesian import BayesianRiskModel, create_default_risk_context
from .domain import PlanningState
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
from .scenario import create_default_scenario


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _route(result) -> tuple[tuple[int, int], ...]:
    positions = [result.plan[0].before.robot_position] if result.plan else []
    positions.extend(step.after.robot_position for step in result.plan)
    return tuple(positions)


def main() -> None:
    """Compara A* clásico contra A* sensible al riesgo."""
    scenario = create_default_scenario()
    initial_state = PlanningState(
        robot_position=(0, 0),
        battery=65,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    model = BayesianRiskModel(create_default_risk_context())
    risk_cost = RiskAwareCost(model=model, risk_weight=5.0)

    baseline = astar_plan(
        initial_state,
        scenario,
        logistics_heuristic,
    )

    risk_aware = astar_plan(
        initial_state,
        scenario,
        logistics_heuristic,
        transition_cost=risk_cost,
    )

    baseline_risk = sum(
        model.estimate_transition(step).combined_risk
        for step in baseline.plan
    )
    selected_risk = sum(
        model.estimate_transition(step).combined_risk
        for step in risk_aware.plan
    )

    logger.info("=== A* clásico ===")
    logger.info("Acciones: %d", baseline.actions_count)
    logger.info("Costo base: %.2f", baseline.total_cost)
    logger.info("Riesgo acumulado: %.3f", baseline_risk)
    logger.info("Ruta: %s", _route(baseline))

    logger.info("=== A* + Bayes ===")
    logger.info("Acciones: %d", risk_aware.actions_count)
    logger.info("Costo ajustado: %.3f", risk_aware.total_cost)
    logger.info("Riesgo acumulado: %.3f", selected_risk)
    logger.info("Estados expandidos: %d", risk_aware.expanded_states)
    logger.info("Ruta: %s", _route(risk_aware))
    logger.info("Meta alcanzada: %s", risk_aware.final_state.delivered)

    logger.info("=== Detalle probabilístico del plan seleccionado ===")
    for index, step in enumerate(risk_aware.plan, start=1):
        estimate = model.estimate_transition(step)
        if estimate.combined_risk > 0:
            logger.info(
                "%02d | %s -> %s | P(bloqueo)=%.2f | "
                "P(fallo)=%.2f | riesgo=%.3f",
                index,
                step.before.robot_position,
                step.after.robot_position,
                estimate.blockage_probability,
                estimate.movement_failure_probability,
                estimate.combined_risk,
            )


if __name__ == "__main__":
    main()
