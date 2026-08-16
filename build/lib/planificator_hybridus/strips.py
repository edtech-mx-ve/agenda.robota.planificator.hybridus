"""Operadores STRIPS del dominio logístico."""

from __future__ import annotations

from dataclasses import replace

from .domain import (
    Action,
    ActionType,
    PlanningState,
    Position,
    Transition,
)
from .scenario import WarehouseScenario


class ActionNotApplicableError(ValueError):
    """La acción no cumple sus precondiciones."""


def _position_fact(name: str, position: Position) -> str:
    """Crea una representación legible de un hecho posicional."""
    return f"{name}({position[0]},{position[1]})"


def move(
    state: PlanningState,
    destination: Position,
    scenario: WarehouseScenario,
) -> Transition:
    """Mueve el robot a una celda ortogonal adyacente."""
    preconditions = (
        _position_fact("robot_en", state.robot_position),
        _position_fact("transitable", destination),
        "bateria_mayor_que_0",
    )

    if destination not in scenario.neighbors(state.robot_position):
        raise ActionNotApplicableError(
            "MOVE requiere una celda adyacente y transitable."
        )

    if state.battery <= 0:
        raise ActionNotApplicableError("MOVE requiere batería disponible.")

    action = Action(
        action_type=ActionType.MOVE,
        origin=state.robot_position,
        destination=destination,
        cost=1.0,
    )

    new_state = replace(
        state,
        robot_position=destination,
        battery=state.battery - 1,
    )

    return Transition(
        action=action,
        before=state,
        after=new_state,
        preconditions=preconditions,
        add_effects=(_position_fact("robot_en", destination),),
        del_effects=(_position_fact("robot_en", state.robot_position),),
    )


def pick_up(state: PlanningState) -> Transition:
    """Recoge el paquete cuando robot y paquete coinciden."""
    if state.delivered:
        raise ActionNotApplicableError("El paquete ya fue entregado.")

    if state.carrying:
        raise ActionNotApplicableError("El robot ya transporta el paquete.")

    if state.package_position != state.robot_position:
        raise ActionNotApplicableError(
            "Robot y paquete deben estar en la misma posición."
        )

    action = Action(
        action_type=ActionType.PICK_UP,
        origin=state.robot_position,
        destination=state.robot_position,
    )

    new_state = replace(
        state,
        package_position=None,
        carrying=True,
    )

    return Transition(
        action=action,
        before=state,
        after=new_state,
        preconditions=(
            _position_fact("robot_en", state.robot_position),
            _position_fact("paquete_en", state.robot_position),
            "robot_libre",
        ),
        add_effects=("transportando_paquete",),
        del_effects=(
            _position_fact("paquete_en", state.robot_position),
            "robot_libre",
        ),
    )


def deliver(state: PlanningState) -> Transition:
    """Entrega el paquete en su destino."""
    if not state.carrying:
        raise ActionNotApplicableError(
            "DELIVER requiere que el robot transporte el paquete."
        )

    if state.robot_position != state.package_destination:
        raise ActionNotApplicableError(
            "El robot debe encontrarse en el destino del paquete."
        )

    action = Action(
        action_type=ActionType.DELIVER,
        origin=state.robot_position,
        destination=state.robot_position,
    )

    new_state = replace(
        state,
        carrying=False,
        delivered=True,
        package_position=None,
    )

    return Transition(
        action=action,
        before=state,
        after=new_state,
        preconditions=(
            "transportando_paquete",
            _position_fact("robot_en", state.robot_position),
            _position_fact("destino_paquete", state.package_destination),
        ),
        add_effects=("paquete_entregado", "robot_libre"),
        del_effects=("transportando_paquete",),
    )


def recharge(
    state: PlanningState,
    scenario: WarehouseScenario,
) -> Transition:
    """Recarga completamente la batería."""
    if state.robot_position != scenario.recharge_station:
        raise ActionNotApplicableError(
            "RECHARGE solo puede ejecutarse en la estación."
        )

    if state.battery == 100:
        raise ActionNotApplicableError(
            "La batería ya está completamente cargada."
        )

    action = Action(
        action_type=ActionType.RECHARGE,
        origin=state.robot_position,
        destination=state.robot_position,
    )

    new_state = replace(state, battery=100)

    return Transition(
        action=action,
        before=state,
        after=new_state,
        preconditions=(
            _position_fact("robot_en", scenario.recharge_station),
            "estacion_recarga",
        ),
        add_effects=("bateria_100",),
        del_effects=(f"bateria_{state.battery}",),
    )


def successors(
    state: PlanningState,
    scenario: WarehouseScenario,
) -> tuple[Transition, ...]:
    """Genera todas las transiciones aplicables desde un estado."""
    transitions: list[Transition] = []

    if state.battery > 0:
        for destination in scenario.neighbors(state.robot_position):
            transitions.append(move(state, destination, scenario))

    if (
        not state.delivered
        and not state.carrying
        and state.package_position == state.robot_position
    ):
        transitions.append(pick_up(state))

    if state.carrying and state.robot_position == state.package_destination:
        transitions.append(deliver(state))

    if (
        state.robot_position == scenario.recharge_station
        and state.battery < 100
    ):
        transitions.append(recharge(state, scenario))

    return tuple(transitions)
