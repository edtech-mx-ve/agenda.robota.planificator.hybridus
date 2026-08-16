"""Búsqueda A* para el dominio STRIPS de Agenda Robota Planificator Hybridus."""

from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import inf
from typing import Callable

from .domain import PlanningState, Transition
from .scenario import WarehouseScenario
from .strips import successors


Heuristic = Callable[[PlanningState], float]
TransitionCost = Callable[[Transition], float]


class PlanningSearchError(RuntimeError):
    """Error base del proceso de búsqueda."""


class NoPlanFoundError(PlanningSearchError):
    """No se encontró un plan dentro de los límites configurados."""


@dataclass(frozen=True, slots=True)
class SearchResult:
    """Resultado reproducible de una búsqueda A*."""

    plan: tuple[Transition, ...]
    total_cost: float
    expanded_states: int
    generated_states: int
    final_state: PlanningState

    @property
    def actions_count(self) -> int:
        """Número de acciones del plan."""
        return len(self.plan)


def is_goal(state: PlanningState) -> bool:
    """La meta del Sprint 2 es entregar el paquete."""
    return state.delivered


def _reconstruct_plan(
    goal: PlanningState,
    parents: dict[PlanningState, tuple[PlanningState, Transition]],
) -> tuple[Transition, ...]:
    """Reconstruye el plan desde la meta hasta el estado inicial."""
    path: list[Transition] = []
    current = goal

    while current in parents:
        previous, transition = parents[current]
        path.append(transition)
        current = previous

    path.reverse()
    return tuple(path)


def astar_plan(
    initial_state: PlanningState,
    scenario: WarehouseScenario,
    heuristic: Heuristic,
    *,
    transition_cost: TransitionCost | None = None,
    max_expanded_states: int = 10_000,
) -> SearchResult:
    """Busca un plan con A* usando costo acumulado + heurística.

    Args:
        initial_state: Estado de inicio.
        scenario: Configuración estática del almacén.
        heuristic: Función h(n).
        transition_cost: Función de costo por transición. Si se omite,
            utiliza ``transition.action.cost``.
        max_expanded_states: Límite defensivo de expansión.

    Raises:
        ValueError: Si el límite no es positivo o el estado inicial es inválido.
        NoPlanFoundError: Si no existe solución dentro del límite.
    """
    if max_expanded_states <= 0:
        raise ValueError("max_expanded_states debe ser mayor que cero.")

    cost_function: TransitionCost = (
        transition_cost
        if transition_cost is not None
        else lambda transition: transition.action.cost
    )

    if not scenario.is_transitable(initial_state.robot_position):
        raise ValueError("La posición inicial del robot no es transitable.")

    if (
        initial_state.package_position is not None
        and not scenario.is_transitable(initial_state.package_position)
    ):
        raise ValueError("La posición inicial del paquete no es transitable.")

    if not scenario.is_transitable(initial_state.package_destination):
        raise ValueError("El destino del paquete no es transitable.")

    if is_goal(initial_state):
        return SearchResult(
            plan=(),
            total_cost=0.0,
            expanded_states=0,
            generated_states=1,
            final_state=initial_state,
        )

    tie_breaker = count()
    frontier: list[tuple[float, int, float, PlanningState]] = []

    initial_h = heuristic(initial_state)
    if initial_h < 0:
        raise ValueError("La heurística no puede devolver valores negativos.")

    heappush(frontier, (initial_h, next(tie_breaker), 0.0, initial_state))

    best_g: dict[PlanningState, float] = {initial_state: 0.0}
    parents: dict[PlanningState, tuple[PlanningState, Transition]] = {}

    expanded = 0
    generated = 1

    while frontier:
        _, _, current_g, current = heappop(frontier)

        # Entrada obsoleta de la cola de prioridad.
        if current_g != best_g.get(current):
            continue

        if is_goal(current):
            plan = _reconstruct_plan(current, parents)
            return SearchResult(
                plan=plan,
                total_cost=current_g,
                expanded_states=expanded,
                generated_states=generated,
                final_state=current,
            )

        if expanded >= max_expanded_states:
            raise NoPlanFoundError(
                "Se alcanzó el límite de estados expandidos sin encontrar un plan."
            )

        expanded += 1

        for transition in successors(current, scenario):
            next_state = transition.after
            step_cost = cost_function(transition)
            if step_cost <= 0:
                raise ValueError("El costo de transición debe ser positivo.")
            tentative_g = current_g + step_cost

            if tentative_g >= best_g.get(next_state, inf):
                continue

            h_value = heuristic(next_state)
            if h_value < 0:
                raise ValueError(
                    "La heurística no puede devolver valores negativos."
                )

            best_g[next_state] = tentative_g
            parents[next_state] = (current, transition)
            generated += 1

            heappush(
                frontier,
                (
                    tentative_g + h_value,
                    next(tie_breaker),
                    tentative_g,
                    next_state,
                ),
            )

    raise NoPlanFoundError("No existe un plan para el escenario proporcionado.")
