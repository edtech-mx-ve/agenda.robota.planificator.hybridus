"""Búsqueda BFS de referencia para evaluación experimental.

P0 = STRIPS + BFS.

BFS se usa como línea base no informada. En este proyecto las acciones tienen
costo base unitario, por lo que BFS encuentra un plan mínimo en número de
acciones dentro del modelo STRIPS determinista, aunque ignora el riesgo
bayesiano durante la búsqueda.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .domain import PlanningState, Transition
from .scenario import WarehouseScenario
from .strips import successors


class BFSNoPlanFoundError(RuntimeError):
    """No se encontró un plan dentro del límite configurado."""


@dataclass(frozen=True, slots=True)
class BFSResult:
    """Resultado de una búsqueda BFS."""

    plan: tuple[Transition, ...]
    total_cost: float
    expanded_states: int
    generated_states: int
    final_state: PlanningState

    @property
    def actions_count(self) -> int:
        return len(self.plan)


def _reconstruct(
    goal: PlanningState,
    parents: dict[PlanningState, tuple[PlanningState, Transition]],
) -> tuple[Transition, ...]:
    path: list[Transition] = []
    current = goal
    while current in parents:
        previous, transition = parents[current]
        path.append(transition)
        current = previous
    path.reverse()
    return tuple(path)


def bfs_plan(
    initial_state: PlanningState,
    scenario: WarehouseScenario,
    *,
    max_expanded_states: int = 25_000,
) -> BFSResult:
    """Busca una solución por niveles sobre los sucesores STRIPS."""
    if max_expanded_states <= 0:
        raise ValueError("max_expanded_states debe ser mayor que cero.")

    if not scenario.is_transitable(initial_state.robot_position):
        raise ValueError("La posición inicial del robot no es transitable.")

    if initial_state.delivered:
        return BFSResult(
            plan=(),
            total_cost=0.0,
            expanded_states=0,
            generated_states=1,
            final_state=initial_state,
        )

    queue = deque([initial_state])
    visited = {initial_state}
    parents: dict[PlanningState, tuple[PlanningState, Transition]] = {}

    expanded = 0
    generated = 1

    while queue:
        current = queue.popleft()

        if expanded >= max_expanded_states:
            raise BFSNoPlanFoundError(
                "Se alcanzó el límite de estados expandidos."
            )

        expanded += 1

        for transition in successors(current, scenario):
            nxt = transition.after
            if nxt in visited:
                continue

            visited.add(nxt)
            parents[nxt] = (current, transition)
            generated += 1

            if nxt.delivered:
                plan = _reconstruct(nxt, parents)
                return BFSResult(
                    plan=plan,
                    total_cost=sum(
                        step.action.cost for step in plan
                    ),
                    expanded_states=expanded,
                    generated_states=generated,
                    final_state=nxt,
                )

            queue.append(nxt)

    raise BFSNoPlanFoundError(
        "No existe un plan para el escenario proporcionado."
    )
