"""Diagnóstico energético del dominio logístico.

La batería ya participa en STRIPS: MOVE consume una unidad y RECHARGE restaura
la batería al 100 %. Este módulo hace esa lógica visible y explicable antes y
después de la búsqueda.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .domain import ActionType, PlanningState, Position, Transition
from .scenario import WarehouseScenario


class EnergyInfeasibleError(RuntimeError):
    """La energía inicial no permite completar ni alcanzar una recarga."""


@dataclass(frozen=True, slots=True)
class InitialEnergyAssessment:
    """Diagnóstico de factibilidad energética antes de planificar."""

    battery: int
    direct_moves_required: int | None
    moves_to_recharge: int | None
    recharge_needed: bool
    recharge_reachable: bool
    message: str


@dataclass(frozen=True, slots=True)
class PlanEnergySummary:
    """Resumen energético de un plan ya construido."""

    initial_battery: int
    final_battery: int
    minimum_battery: int
    recharge_count: int
    recharge_used: bool


def shortest_path_length(
    scenario: WarehouseScenario,
    start: Position,
    goal: Position,
) -> int | None:
    """Distancia mínima real, respetando límites y obstáculos."""
    if not scenario.is_transitable(start) or not scenario.is_transitable(goal):
        return None
    if start == goal:
        return 0

    queue = deque([(start, 0)])
    visited = {start}

    while queue:
        current, distance = queue.popleft()
        for neighbor in scenario.neighbors(current):
            if neighbor in visited:
                continue
            if neighbor == goal:
                return distance + 1
            visited.add(neighbor)
            queue.append((neighbor, distance + 1))

    return None


def assess_initial_energy(
    state: PlanningState,
    scenario: WarehouseScenario,
) -> InitialEnergyAssessment:
    """Determina si la batería basta o si hace falta/desbloquea una recarga.

    Para el estado inicial normal (paquete aún no recogido), el mínimo directo
    se estima con distancias reales:
        robot -> paquete -> destino.

    Si ese mínimo supera la batería, la estación de recarga pasa a ser
    necesaria. Si tampoco es alcanzable con la batería actual, el problema es
    energéticamente inviable.
    """
    if state.delivered:
        return InitialEnergyAssessment(
            battery=state.battery,
            direct_moves_required=0,
            moves_to_recharge=shortest_path_length(
                scenario, state.robot_position, scenario.recharge_station
            ),
            recharge_needed=False,
            recharge_reachable=True,
            message="La meta ya está satisfecha.",
        )

    if state.carrying:
        to_goal = shortest_path_length(
            scenario,
            state.robot_position,
            state.package_destination,
        )
        direct_moves = to_goal
    else:
        if state.package_position is None:
            raise ValueError(
                "El paquete debe tener posición cuando aún no se transporta."
            )
        to_package = shortest_path_length(
            scenario,
            state.robot_position,
            state.package_position,
        )
        package_to_goal = shortest_path_length(
            scenario,
            state.package_position,
            state.package_destination,
        )
        direct_moves = (
            None
            if to_package is None or package_to_goal is None
            else to_package + package_to_goal
        )

    to_recharge = shortest_path_length(
        scenario,
        state.robot_position,
        scenario.recharge_station,
    )

    if direct_moves is None:
        raise EnergyInfeasibleError(
            "No existe conectividad espacial entre robot, paquete y destino."
        )

    recharge_needed = state.battery < direct_moves
    recharge_reachable = (
        to_recharge is not None and state.battery >= to_recharge
    )

    if recharge_needed and not recharge_reachable:
        recharge_label = (
            "inalcanzable"
            if to_recharge is None
            else f"a {to_recharge} movimientos"
        )
        raise EnergyInfeasibleError(
            "Plan energéticamente inviable: "
            f"batería disponible={state.battery}; "
            f"mínimo directo={direct_moves} movimientos; "
            f"estación de recarga={recharge_label}. "
            "La batería no permite completar la misión ni alcanzar la estación."
        )

    if recharge_needed:
        message = (
            f"Recarga necesaria: la misión directa requiere al menos "
            f"{direct_moves} movimientos y la batería inicial es "
            f"{state.battery}. La estación puede alcanzarse en "
            f"{to_recharge} movimientos; el planificador debe insertar "
            "RECHARGE."
        )
    else:
        message = (
            f"Recarga no necesaria: batería={state.battery} y mínimo "
            f"directo={direct_moves} movimientos."
        )

    return InitialEnergyAssessment(
        battery=state.battery,
        direct_moves_required=direct_moves,
        moves_to_recharge=to_recharge,
        recharge_needed=recharge_needed,
        recharge_reachable=recharge_reachable,
        message=message,
    )


def summarize_plan_energy(
    initial_state: PlanningState,
    plan: tuple[Transition, ...],
) -> PlanEnergySummary:
    """Resume consumo y recargas efectivamente incluidas en el plan."""
    batteries = [initial_state.battery]
    recharge_count = 0

    for transition in plan:
        batteries.append(transition.after.battery)
        if transition.action.action_type is ActionType.RECHARGE:
            recharge_count += 1

    return PlanEnergySummary(
        initial_battery=initial_state.battery,
        final_battery=batteries[-1],
        minimum_battery=min(batteries),
        recharge_count=recharge_count,
        recharge_used=recharge_count > 0,
    )
