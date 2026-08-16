"""Demostración mínima del núcleo STRIPS."""

from __future__ import annotations

import logging

from .domain import PlanningState
from .scenario import create_default_scenario
from .strips import move, pick_up


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Ejecuta una secuencia manual para validar el núcleo STRIPS."""
    scenario = create_default_scenario()

    state = PlanningState(
        robot_position=(0, 0),
        battery=65,
        package_position=(0, 2),
        package_destination=(5, 5),
    )

    logger.info("Estado inicial: %s", state)

    first = move(state, (0, 1), scenario)
    logger.info("Acción: %s", first.action.action_type.value)
    logger.info("PRE: %s", first.preconditions)
    logger.info("ADD: %s", first.add_effects)
    logger.info("DEL: %s", first.del_effects)

    second = move(first.after, (0, 2), scenario)
    third = pick_up(second.after)

    logger.info("Paquete recogido: %s", third.after.carrying)
    logger.info("Batería restante: %d", third.after.battery)
    logger.info("Sprint 1 ejecutado correctamente.")


if __name__ == "__main__":
    main()
