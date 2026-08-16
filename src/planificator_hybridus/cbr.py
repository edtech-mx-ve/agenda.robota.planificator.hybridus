"""Razonamiento Basado en Casos (CBR) para planificación logística.

Implementa el ciclo clásico:

    Retrieve -> Reuse -> Revise -> Retain

El módulo no reemplaza a STRIPS, A* ni Bayes. CBR aporta memoria experiencial:
recupera problemas previos similares y ofrece sus planes como referencia para
el coordinador de planificación.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable
import json
import math
import uuid

from .domain import ActionType, PlanningState, Position, Transition
from .scenario import WarehouseScenario


def _manhattan(a: Position, b: Position) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass(frozen=True, slots=True)
class PlanningCase:
    """Caso histórico utilizado por el razonador CBR."""

    case_id: str
    robot_start: Position
    package_start: Position
    package_destination: Position
    battery: int
    obstacles: frozenset[Position]
    action_types: tuple[str, ...]
    total_cost: float
    total_risk: float
    success: bool

    def __post_init__(self) -> None:
        if not self.case_id.strip():
            raise ValueError("case_id no puede estar vacío.")
        if not 0 <= self.battery <= 100:
            raise ValueError("battery debe estar entre 0 y 100.")
        if self.total_cost < 0:
            raise ValueError("total_cost no puede ser negativo.")
        if self.total_risk < 0:
            raise ValueError("total_risk no puede ser negativo.")


@dataclass(frozen=True, slots=True)
class CaseQuery:
    """Representación compacta de un nuevo problema para recuperación."""

    robot_start: Position
    package_start: Position
    package_destination: Position
    battery: int
    obstacles: frozenset[Position]

    def __post_init__(self) -> None:
        if not 0 <= self.battery <= 100:
            raise ValueError("battery debe estar entre 0 y 100.")


@dataclass(frozen=True, slots=True)
class SimilarityWeights:
    """Pesos configurables de la función de similitud."""

    robot_start: float = 0.15
    package_start: float = 0.25
    destination: float = 0.30
    battery: float = 0.10
    obstacles: float = 0.20

    def __post_init__(self) -> None:
        values = (
            self.robot_start,
            self.package_start,
            self.destination,
            self.battery,
            self.obstacles,
        )
        if any(value < 0 for value in values):
            raise ValueError("Los pesos de similitud no pueden ser negativos.")
        if not math.isclose(sum(values), 1.0, abs_tol=1e-9):
            raise ValueError("Los pesos de similitud deben sumar 1.0.")


@dataclass(frozen=True, slots=True)
class RetrievedCase:
    """Caso recuperado junto con su similitud."""

    case: PlanningCase
    similarity: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.similarity <= 1.0:
            raise ValueError("similarity debe estar entre 0 y 1.")


@dataclass(frozen=True, slots=True)
class ReuseAssessment:
    """Resultado de comprobar si un caso puede reutilizarse como referencia."""

    case_id: str
    similarity: float
    reusable: bool
    reasons: tuple[str, ...]
    suggested_action_types: tuple[str, ...]


def _position_similarity(a: Position, b: Position, rows: int, cols: int) -> float:
    max_distance = max(1, (rows - 1) + (cols - 1))
    return max(0.0, 1.0 - (_manhattan(a, b) / max_distance))


def _battery_similarity(a: int, b: int) -> float:
    return max(0.0, 1.0 - abs(a - b) / 100.0)


def _jaccard_similarity(a: frozenset[Position], b: frozenset[Position]) -> float:
    union = a | b
    if not union:
        return 1.0
    return len(a & b) / len(union)


def case_similarity(
    query: CaseQuery,
    case: PlanningCase,
    scenario: WarehouseScenario,
    weights: SimilarityWeights = SimilarityWeights(),
) -> float:
    """Calcula similitud ponderada entre problema nuevo y caso histórico."""
    score = (
        weights.robot_start
        * _position_similarity(
            query.robot_start,
            case.robot_start,
            scenario.rows,
            scenario.cols,
        )
        + weights.package_start
        * _position_similarity(
            query.package_start,
            case.package_start,
            scenario.rows,
            scenario.cols,
        )
        + weights.destination
        * _position_similarity(
            query.package_destination,
            case.package_destination,
            scenario.rows,
            scenario.cols,
        )
        + weights.battery
        * _battery_similarity(query.battery, case.battery)
        + weights.obstacles
        * _jaccard_similarity(query.obstacles, case.obstacles)
    )
    return min(1.0, max(0.0, score))


class CaseRepository:
    """Repositorio JSON seguro y explícito de casos CBR."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> tuple[PlanningCase, ...]:
        """Carga casos. Un archivo inexistente equivale a base vacía."""
        if not self._path.exists():
            return ()

        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Base CBR inválida: {self._path}"
            ) from exc

        if not isinstance(raw, list):
            raise ValueError("La base CBR debe contener una lista JSON.")

        cases: list[PlanningCase] = []
        for item in raw:
            cases.append(
                PlanningCase(
                    case_id=str(item["case_id"]),
                    robot_start=tuple(item["robot_start"]),
                    package_start=tuple(item["package_start"]),
                    package_destination=tuple(item["package_destination"]),
                    battery=int(item["battery"]),
                    obstacles=frozenset(tuple(p) for p in item["obstacles"]),
                    action_types=tuple(item["action_types"]),
                    total_cost=float(item["total_cost"]),
                    total_risk=float(item["total_risk"]),
                    success=bool(item["success"]),
                )
            )
        return tuple(cases)

    def save(self, cases: Iterable[PlanningCase]) -> None:
        """Escribe la base de casos mediante reemplazo controlado."""
        self._path.parent.mkdir(parents=True, exist_ok=True)

        payload = []
        for case in cases:
            payload.append(
                {
                    "case_id": case.case_id,
                    "robot_start": list(case.robot_start),
                    "package_start": list(case.package_start),
                    "package_destination": list(case.package_destination),
                    "battery": case.battery,
                    "obstacles": [list(p) for p in sorted(case.obstacles)],
                    "action_types": list(case.action_types),
                    "total_cost": case.total_cost,
                    "total_risk": case.total_risk,
                    "success": case.success,
                }
            )

        temp = self._path.with_suffix(self._path.suffix + ".tmp")
        temp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp.replace(self._path)

    def append(self, case: PlanningCase) -> None:
        """Agrega un caso si su identificador aún no existe."""
        cases = list(self.load())
        if any(existing.case_id == case.case_id for existing in cases):
            raise ValueError(f"El caso {case.case_id!r} ya existe.")
        cases.append(case)
        self.save(cases)


class CBRReasoner:
    """Implementa Retrieve, Reuse, Revise y Retain."""

    def __init__(
        self,
        repository: CaseRepository,
        *,
        weights: SimilarityWeights = SimilarityWeights(),
        reuse_threshold: float = 0.70,
    ) -> None:
        if not 0.0 <= reuse_threshold <= 1.0:
            raise ValueError("reuse_threshold debe estar entre 0 y 1.")
        self._repository = repository
        self._weights = weights
        self._reuse_threshold = reuse_threshold

    def retrieve(
        self,
        query: CaseQuery,
        scenario: WarehouseScenario,
        *,
        top_k: int = 3,
        successful_only: bool = True,
    ) -> tuple[RetrievedCase, ...]:
        """Recupera los casos más similares, ordenados descendentemente."""
        if top_k <= 0:
            raise ValueError("top_k debe ser mayor que cero.")

        cases = self._repository.load()
        if successful_only:
            cases = tuple(case for case in cases if case.success)

        ranked = [
            RetrievedCase(
                case=case,
                similarity=case_similarity(
                    query,
                    case,
                    scenario,
                    self._weights,
                ),
            )
            for case in cases
        ]
        ranked.sort(key=lambda item: item.similarity, reverse=True)
        return tuple(ranked[:top_k])

    def reuse(
        self,
        retrieved: RetrievedCase,
        query: CaseQuery,
        scenario: WarehouseScenario,
    ) -> ReuseAssessment:
        """Comprueba si el plan histórico puede servir como referencia.

        Sprint 4 reutiliza la secuencia de tipos de acción como orientación,
        no como plan ejecutable directo. El nuevo problema siempre deberá ser
        validado posteriormente por STRIPS y el planificador.
        """
        reasons: list[str] = []

        if retrieved.similarity < self._reuse_threshold:
            reasons.append(
                "Similitud inferior al umbral de reutilización."
            )

        if query.package_destination != retrieved.case.package_destination:
            reasons.append(
                "El destino difiere; el caso requiere adaptación."
            )

        newly_blocked = query.obstacles - retrieved.case.obstacles
        if newly_blocked:
            reasons.append(
                "Existen obstáculos nuevos respecto del caso histórico."
            )

        reusable = retrieved.similarity >= self._reuse_threshold

        return ReuseAssessment(
            case_id=retrieved.case.case_id,
            similarity=retrieved.similarity,
            reusable=reusable,
            reasons=tuple(reasons),
            suggested_action_types=retrieved.case.action_types,
        )

    @staticmethod
    def revise(
        *,
        plan_success: bool,
        total_cost: float,
        total_risk: float,
    ) -> tuple[bool, tuple[str, ...]]:
        """Evalúa el resultado observado antes de retener experiencia."""
        notes: list[str] = []

        if not plan_success:
            notes.append("El plan no alcanzó la meta.")

        if total_cost < 0:
            raise ValueError("total_cost no puede ser negativo.")
        if total_risk < 0:
            raise ValueError("total_risk no puede ser negativo.")

        if total_risk > 1.5:
            notes.append(
                "El riesgo acumulado es alto; conservar solo para análisis."
            )

        approved = plan_success
        return approved, tuple(notes)

    def retain(
        self,
        *,
        initial_state: PlanningState,
        scenario: WarehouseScenario,
        plan: tuple[Transition, ...],
        total_cost: float,
        total_risk: float,
        success: bool,
        case_id: str | None = None,
    ) -> PlanningCase:
        """Retiene una nueva experiencia validada en el repositorio."""
        if initial_state.package_position is None:
            raise ValueError(
                "El estado inicial debe contener la posición del paquete."
            )

        approved, _ = self.revise(
            plan_success=success,
            total_cost=total_cost,
            total_risk=total_risk,
        )
        if not approved:
            raise ValueError(
                "No se retienen automáticamente experiencias fallidas."
            )

        new_case = PlanningCase(
            case_id=case_id or f"CASE-{uuid.uuid4().hex[:8].upper()}",
            robot_start=initial_state.robot_position,
            package_start=initial_state.package_position,
            package_destination=initial_state.package_destination,
            battery=initial_state.battery,
            obstacles=scenario.obstacles,
            action_types=tuple(
                transition.action.action_type.value
                for transition in plan
            ),
            total_cost=total_cost,
            total_risk=total_risk,
            success=success,
        )
        self._repository.append(new_case)
        return new_case


def build_query(
    state: PlanningState,
    scenario: WarehouseScenario,
) -> CaseQuery:
    """Construye una consulta CBR desde un estado inicial."""
    if state.package_position is None:
        raise ValueError(
            "La consulta CBR requiere posición inicial del paquete."
        )
    return CaseQuery(
        robot_start=state.robot_position,
        package_start=state.package_position,
        package_destination=state.package_destination,
        battery=state.battery,
        obstacles=scenario.obstacles,
    )
