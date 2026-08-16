"""Explicabilidad comparativa de rutas.

Compara:
- una referencia A* de costo base (ruta corta),
- el plan híbrido seleccionado con costo ajustado por riesgo.

La comparación no altera el plan final: explica por qué Bayes puede preferir
una ruta más larga si evita celdas de riesgo alto.
"""

from __future__ import annotations

from dataclasses import dataclass

from .astar import astar_plan
from .bayesian import BayesianRiskModel
from .domain import ActionType, PlanningState, Position, Transition
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
from .scenario import WarehouseScenario


@dataclass(frozen=True, slots=True)
class RouteMetrics:
    """Métricas comparables de una ruta."""

    move_cells: tuple[Position, ...]
    actions: int
    moves: int
    base_cost: float
    total_risk: float
    risk_adjusted_cost: float


@dataclass(frozen=True, slots=True)
class RouteDecisionExplanation:
    """Explicación de selección entre ruta corta y ruta sensible al riesgo."""

    baseline: RouteMetrics
    selected: RouteMetrics
    differs: bool
    reason: str
    avoided_high_risk_cells: tuple[Position, ...]


def _route_cells(
    initial_state: PlanningState,
    plan: tuple[Transition, ...],
) -> tuple[Position, ...]:
    cells: list[Position] = [initial_state.robot_position]
    for step in plan:
        if step.action.action_type is ActionType.MOVE:
            cells.append(step.after.robot_position)
    return tuple(cells)


def _metrics(
    initial_state: PlanningState,
    plan: tuple[Transition, ...],
    risk_model: BayesianRiskModel,
    risk_cost: RiskAwareCost,
) -> RouteMetrics:
    total_risk = sum(
        risk_model.estimate_transition(step).combined_risk
        for step in plan
    )
    adjusted = sum(risk_cost(step) for step in plan)
    moves = sum(
        step.action.action_type is ActionType.MOVE
        for step in plan
    )
    return RouteMetrics(
        move_cells=_route_cells(initial_state, plan),
        actions=len(plan),
        moves=moves,
        base_cost=sum(step.action.cost for step in plan),
        total_risk=total_risk,
        risk_adjusted_cost=adjusted,
    )


def explain_route_choice(
    *,
    initial_state: PlanningState,
    selected_plan: tuple[Transition, ...],
    scenario: WarehouseScenario,
    risk_model: BayesianRiskModel,
    risk_weight: float = 5.0,
) -> RouteDecisionExplanation:
    """Compara el plan seleccionado con una referencia de costo base."""
    risk_cost = RiskAwareCost(risk_model, risk_weight=risk_weight)

    baseline_result = astar_plan(
        initial_state,
        scenario,
        logistics_heuristic,
    )

    baseline = _metrics(
        initial_state,
        baseline_result.plan,
        risk_model,
        risk_cost,
    )
    selected = _metrics(
        initial_state,
        selected_plan,
        risk_model,
        risk_cost,
    )

    differs = baseline.move_cells != selected.move_cells

    baseline_cells = set(baseline.move_cells)
    selected_cells = set(selected.move_cells)

    avoided: list[Position] = []
    for cell in baseline_cells - selected_cells:
        if risk_model.blockage_probability(cell) >= 0.40:
            avoided.append(cell)

    avoided_tuple = tuple(sorted(avoided))

    if not differs:
        reason = (
            "La ruta de menor costo base coincide con la ruta seleccionada; "
            "el ajuste bayesiano no requiere un desvío."
        )
    elif selected.risk_adjusted_cost < baseline.risk_adjusted_cost:
        reason = (
            "Se eligió una ruta más segura porque su costo ajustado por riesgo "
            "es menor que el de la ruta corta, aunque use más movimientos."
        )
    elif abs(selected.risk_adjusted_cost - baseline.risk_adjusted_cost) < 1e-9:
        if selected.moves <= baseline.moves:
            reason = (
                "Ambas alternativas tienen costo ajustado equivalente; "
                "se favorece la que no aumenta el número de movimientos."
            )
        else:
            reason = (
                "Las alternativas tienen costo ajustado equivalente; "
                "la diferencia proviene del orden determinista de expansión."
            )
    else:
        reason = (
            "La ruta seleccionada conserva la decisión del coordinador híbrido. "
            "La comparación muestra que la referencia corta tendría menor costo "
            "ajustado; este caso debe revisarse como posible criterio de desempate."
        )

    return RouteDecisionExplanation(
        baseline=baseline,
        selected=selected,
        differs=differs,
        reason=reason,
        avoided_high_risk_cells=avoided_tuple,
    )
