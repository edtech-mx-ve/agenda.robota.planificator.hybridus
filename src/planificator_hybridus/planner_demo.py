"""Demostración automática del Sprint 2: STRIPS + A* + heurística."""

from __future__ import annotations

import logging

from .astar import astar_plan
from .domain import PlanningState
from .heuristics import logistics_heuristic
from .scenario import create_default_scenario


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Genera automáticamente un plan de recogida y entrega."""
    scenario = create_default_scenario()
    initial_state = PlanningState(
        robot_position=(0, 0),
        battery=65,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = astar_plan(
        initial_state,
        scenario,
        logistics_heuristic,
    )

    logger.info("Plan encontrado con %d acciones.", result.actions_count)
    logger.info("Costo total: %.1f", result.total_cost)
    logger.info("Estados expandidos: %d", result.expanded_states)
    logger.info("Estados generados: %d", result.generated_states)

    for index, transition in enumerate(result.plan, start=1):
        logger.info(
            "%02d | %-8s | %s -> %s | batería %d -> %d",
            index,
            transition.action.action_type.value,
            transition.before.robot_position,
            transition.after.robot_position,
            transition.before.battery,
            transition.after.battery,
        )

    logger.info("Meta alcanzada: %s", result.final_state.delivered)


if __name__ == "__main__":
    main()
