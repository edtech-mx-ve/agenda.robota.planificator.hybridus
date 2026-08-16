"""Heurísticas admisibles para planificación logística."""

from __future__ import annotations

from .domain import PlanningState, Position


def manhattan(a: Position, b: Position) -> int:
    """Calcula distancia Manhattan entre dos posiciones."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def logistics_heuristic(state: PlanningState) -> float:
    """Estima el costo mínimo restante ignorando obstáculos y recargas.

    La función es deliberadamente optimista:
    - si el paquete ya fue entregado, devuelve 0;
    - si el robot lo transporta, estima movimientos al destino + DELIVER;
    - si aún no lo recoge, estima movimientos al paquete + PICK_UP +
      movimientos al destino + DELIVER.

    Al ignorar obstáculos y necesidades de recarga, no sobreestima el costo
    real en el dominio actual con costos unitarios.
    """
    if state.delivered:
        return 0.0

    if state.carrying:
        return float(
            manhattan(state.robot_position, state.package_destination) + 1
        )

    if state.package_position is None:
        raise ValueError(
            "Estado inconsistente: paquete no entregado ni transportado "
            "sin posición conocida."
        )

    return float(
        manhattan(state.robot_position, state.package_position)
        + 1
        + manhattan(state.package_position, state.package_destination)
        + 1
    )
