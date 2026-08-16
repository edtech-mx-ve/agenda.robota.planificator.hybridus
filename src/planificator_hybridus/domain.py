"""Entidades fundamentales del dominio de planificación."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


Position = tuple[int, int]


class ActionType(str, Enum):
    """Tipos de acciones disponibles en el dominio."""

    MOVE = "move"
    PICK_UP = "pick_up"
    DELIVER = "deliver"
    RECHARGE = "recharge"


@dataclass(frozen=True, slots=True)
class PlanningState:
    """Estado inmutable del robot y del paquete."""

    robot_position: Position
    battery: int
    package_position: Position | None
    package_destination: Position
    carrying: bool = False
    delivered: bool = False

    def __post_init__(self) -> None:
        """Valida invariantes del estado."""
        if not 0 <= self.battery <= 100:
            raise ValueError("La batería debe estar entre 0 y 100.")

        if self.delivered and self.carrying:
            raise ValueError(
                "Un paquete entregado no puede seguir siendo transportado."
            )

        if self.carrying and self.package_position is not None:
            raise ValueError(
                "Si el robot transporta el paquete, este no puede "
                "tener una posición independiente."
            )

        if self.delivered and self.package_position is not None:
            raise ValueError(
                "Un paquete entregado no debe tener una posición pendiente."
            )


@dataclass(frozen=True, slots=True)
class Action:
    """Acción ejecutable sobre un estado."""

    action_type: ActionType
    origin: Position
    destination: Position
    cost: float = 1.0

    def __post_init__(self) -> None:
        """Valida el costo de la acción."""
        if self.cost <= 0:
            raise ValueError("El costo de una acción debe ser positivo.")


@dataclass(frozen=True, slots=True)
class Transition:
    """Traza producida al ejecutar una acción."""

    action: Action
    before: PlanningState
    after: PlanningState
    preconditions: tuple[str, ...]
    add_effects: tuple[str, ...]
    del_effects: tuple[str, ...]
