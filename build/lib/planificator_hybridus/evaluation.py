"""Evaluación comparativa reproducible P0/P1/P2/P3."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from time import perf_counter
import csv
import json
import tempfile

from .astar import astar_plan
from .bayesian import BayesianRiskModel, create_default_risk_context
from .bfs import bfs_plan
from .cbr import CaseRepository
from .coordinator import HybridPlannerCoordinator
from .domain import PlanningState, Transition
from .ethical_coordinator import EthicalHybridPlanner
from .ethics import EthicsSupervisor
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
from .scenario import WarehouseScenario, create_default_scenario


@dataclass(frozen=True, slots=True)
class BenchmarkScenario:
    """Escenario experimental con nombre y estado inicial."""

    name: str
    state: PlanningState


@dataclass(frozen=True, slots=True)
class BenchmarkRecord:
    """Fila normalizada de resultados experimentales."""

    scenario: str
    planner: str
    goal_reached: bool
    actions: int
    total_cost: float
    total_risk: float
    expanded_states: int
    generated_states: int
    elapsed_ms: float
    retrieved_case_id: str | None = None
    similarity: float | None = None
    activated_rules: tuple[str, ...] = ()
    supervision: str | None = None


def _risk_sum(
    model: BayesianRiskModel,
    plan: tuple[Transition, ...],
) -> float:
    return sum(
        model.estimate_transition(step).combined_risk
        for step in plan
    )


def default_benchmark_scenarios() -> tuple[BenchmarkScenario, ...]:
    """Conjunto pequeño y reproducible de problemas 6x6."""
    return (
        BenchmarkScenario(
            name="normal",
            state=PlanningState(
                robot_position=(0, 0),
                battery=70,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
        ),
        BenchmarkScenario(
            name="inicio_alternativo",
            state=PlanningState(
                robot_position=(0, 1),
                battery=65,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
        ),
        BenchmarkScenario(
            name="bateria_critica",
            state=PlanningState(
                robot_position=(0, 1),
                battery=10,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
        ),
    )


class BenchmarkRunner:
    """Ejecuta P0/P1/P2/P3 bajo los mismos problemas."""

    def __init__(
        self,
        scenario: WarehouseScenario | None = None,
        risk_model: BayesianRiskModel | None = None,
        *,
        risk_weight: float = 5.0,
    ) -> None:
        self._scenario = scenario or create_default_scenario()
        self._risk_model = risk_model or BayesianRiskModel(
            create_default_risk_context()
        )
        self._risk_cost = RiskAwareCost(
            self._risk_model,
            risk_weight=risk_weight,
        )

    @staticmethod
    def _timed(callable_):
        start = perf_counter()
        result = callable_()
        elapsed_ms = (perf_counter() - start) * 1000.0
        return result, elapsed_ms

    def _p0(self, item: BenchmarkScenario) -> BenchmarkRecord:
        result, elapsed = self._timed(
            lambda: bfs_plan(item.state, self._scenario)
        )
        return BenchmarkRecord(
            scenario=item.name,
            planner="P0_STRIPS_BFS",
            goal_reached=result.final_state.delivered,
            actions=result.actions_count,
            total_cost=result.total_cost,
            total_risk=_risk_sum(self._risk_model, result.plan),
            expanded_states=result.expanded_states,
            generated_states=result.generated_states,
            elapsed_ms=elapsed,
        )

    def _p1(self, item: BenchmarkScenario) -> BenchmarkRecord:
        result, elapsed = self._timed(
            lambda: astar_plan(
                item.state,
                self._scenario,
                logistics_heuristic,
            )
        )
        return BenchmarkRecord(
            scenario=item.name,
            planner="P1_STRIPS_ASTAR",
            goal_reached=result.final_state.delivered,
            actions=result.actions_count,
            total_cost=result.total_cost,
            total_risk=_risk_sum(self._risk_model, result.plan),
            expanded_states=result.expanded_states,
            generated_states=result.generated_states,
            elapsed_ms=elapsed,
        )

    def _p2(self, item: BenchmarkScenario) -> BenchmarkRecord:
        result, elapsed = self._timed(
            lambda: astar_plan(
                item.state,
                self._scenario,
                logistics_heuristic,
                transition_cost=self._risk_cost,
            )
        )
        return BenchmarkRecord(
            scenario=item.name,
            planner="P2_ASTAR_BAYES",
            goal_reached=result.final_state.delivered,
            actions=result.actions_count,
            total_cost=result.total_cost,
            total_risk=_risk_sum(self._risk_model, result.plan),
            expanded_states=result.expanded_states,
            generated_states=result.generated_states,
            elapsed_ms=elapsed,
        )

    def _p3(
        self,
        item: BenchmarkScenario,
        repository: CaseRepository,
        *,
        retained_case_id: str,
    ) -> BenchmarkRecord:
        core = HybridPlannerCoordinator(
            scenario=self._scenario,
            risk_model=self._risk_model,
            case_repository=repository,
            risk_weight=5.0,
        )
        ethical = EthicalHybridPlanner(
            core,
            supervisor=EthicsSupervisor(),
        )

        result, elapsed = self._timed(
            lambda: ethical.plan(
                item.state,
                retained_case_id=retained_case_id,
            )
        )

        planning = result.planning
        return BenchmarkRecord(
            scenario=item.name,
            planner="P3_HYBRID_FULL",
            goal_reached=planning.goal_reached,
            actions=planning.metrics.actions_count,
            total_cost=planning.metrics.total_cost,
            total_risk=planning.metrics.total_risk,
            expanded_states=planning.metrics.expanded_states,
            generated_states=planning.metrics.generated_states,
            elapsed_ms=elapsed,
            retrieved_case_id=planning.trace.retrieved_case_id,
            similarity=planning.trace.similarity,
            activated_rules=planning.trace.activated_rules,
            supervision=result.ethics.supervision.value,
        )

    def run(
        self,
        scenarios: tuple[BenchmarkScenario, ...] | None = None,
    ) -> tuple[BenchmarkRecord, ...]:
        """Ejecuta todas las configuraciones en orden reproducible.

        P3 conserva su repositorio entre escenarios para poder medir el efecto
        experiencial del CBR en las corridas posteriores.
        """
        items = scenarios or default_benchmark_scenarios()
        records: list[BenchmarkRecord] = []

        with tempfile.TemporaryDirectory() as tmp:
            repository = CaseRepository(Path(tmp) / "benchmark_cases.json")

            for index, item in enumerate(items, start=1):
                records.append(self._p0(item))
                records.append(self._p1(item))
                records.append(self._p2(item))
                records.append(
                    self._p3(
                        item,
                        repository,
                        retained_case_id=f"CASE-BENCH-{index:03d}",
                    )
                )

        return tuple(records)


def save_csv(
    records: tuple[BenchmarkRecord, ...],
    path: Path,
) -> None:
    """Guarda resultados en CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "scenario",
        "planner",
        "goal_reached",
        "actions",
        "total_cost",
        "total_risk",
        "expanded_states",
        "generated_states",
        "elapsed_ms",
        "retrieved_case_id",
        "similarity",
        "activated_rules",
        "supervision",
    ]

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()

        for record in records:
            row = asdict(record)
            row["activated_rules"] = "|".join(record.activated_rules)
            writer.writerow(row)


def save_json(
    records: tuple[BenchmarkRecord, ...],
    path: Path,
) -> None:
    """Guarda resultados en JSON legible."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = []
    for record in records:
        item = asdict(record)
        item["activated_rules"] = list(record.activated_rules)
        payload.append(item)

    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
