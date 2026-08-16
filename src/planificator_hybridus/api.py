"""API FastAPI y dashboard web para Agenda Robota Planificator Hybridus."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
import logging
import json

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import __version__
from .bayesian import BayesianRiskModel, create_default_risk_context
from .cbr import CaseRepository, SimilarityWeights
from .coordinator import HybridPlannerCoordinator
from .domain import PlanningState
from .ethical_coordinator import EthicalHybridPlanner
from .ethics import AuditLogger, EthicsSupervisor
from .energy import (
    EnergyInfeasibleError,
    assess_initial_energy,
    summarize_plan_energy,
)
from .scenario import create_default_scenario
from .route_analysis import explain_route_choice


logger = logging.getLogger(__name__)

PACKAGE_DIR = Path(__file__).resolve().parent
STATIC_DIR = PACKAGE_DIR / "web" / "static"
PROJECT_ROOT = PACKAGE_DIR.parent.parent
RUNTIME_DIR = PROJECT_ROOT / "data" / "runtime"

CBR_CASES_PATH = RUNTIME_DIR / "cases.json"
CBR_REUSE_THRESHOLD = 0.70
CBR_SIMILARITY_WEIGHTS = SimilarityWeights()


class PositionModel(BaseModel):
    """Coordenada válida dentro del tablero 6x6."""

    row: int = Field(ge=0, le=5)
    col: int = Field(ge=0, le=5)

    def as_tuple(self) -> tuple[int, int]:
        return (self.row, self.col)



class CBRCaseResponse(BaseModel):
    """Caso CBR serializado para consulta segura desde la interfaz."""

    case_id: str
    robot_start: tuple[int, int]
    package_start: tuple[int, int]
    destination: tuple[int, int]
    battery: int
    actions_count: int
    action_types: tuple[str, ...]
    total_cost: float
    total_risk: float
    success: bool


class CBRMemoryResponse(BaseModel):
    """Estado observable de la memoria experiencial."""

    version: str
    persistence: str
    reuse_threshold: float
    weights: dict[str, float]
    count: int
    cases: tuple[CBRCaseResponse, ...]


class PlanningRequest(BaseModel):
    """Entrada mínima y validada de la planificación web."""

    robot: PositionModel
    package: PositionModel
    destination: PositionModel
    battery: int = Field(ge=0, le=100)
    retain_case: bool = True

    @field_validator("destination")
    @classmethod
    def destination_not_none(cls, value: PositionModel) -> PositionModel:
        return value


class PlanStepResponse(BaseModel):
    index: int
    action: str
    transition_risk: float
    blockage_probability: float
    movement_failure_probability: float
    origin: tuple[int, int]
    destination: tuple[int, int]
    battery_before: int
    battery_after: int
    preconditions: tuple[str, ...]
    add_effects: tuple[str, ...]
    del_effects: tuple[str, ...]


class PlanningResponse(BaseModel):
    version: str
    goal_reached: bool
    route_reason: str
    route_differs_from_shortest: bool
    shortest_route: tuple[tuple[int, int], ...]
    selected_route: tuple[tuple[int, int], ...]
    shortest_moves: int
    selected_moves: int
    shortest_risk: float
    selected_risk: float
    shortest_adjusted_cost: float
    selected_adjusted_cost: float
    avoided_high_risk_cells: tuple[tuple[int, int], ...]
    energy_message: str
    direct_moves_required: int | None
    moves_to_recharge: int | None
    recharge_needed: bool
    recharge_reachable: bool
    recharge_used: bool
    recharge_count: int
    final_battery: int
    minimum_battery: int
    cbr_memory_before: int
    cbr_memory_after: int
    learned_case_id: str | None
    learning_occurred: bool
    learning_message: str
    reasoning_phases: tuple[str, ...]
    risk_level: str
    supervision: str
    total_cost: float
    total_risk: float
    actions_count: int
    expanded_states: int
    generated_states: int
    retrieved_case_id: str | None
    similarity: float | None
    activated_rules: tuple[str, ...]
    rule_severity: str | None
    retained_case_id: str | None
    explanation: tuple[str, ...]
    plan: tuple[PlanStepResponse, ...]



def _cbr_memory_count() -> int:
    """Cuenta de forma segura los casos persistidos en la memoria CBR."""
    cases_path = CBR_CASES_PATH
    if not cases_path.exists():
        return 0

    try:
        raw = json.loads(cases_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return 0

    return len(raw) if isinstance(raw, list) else 0


@lru_cache(maxsize=1)
def get_planner() -> EthicalHybridPlanner:
    """Construye una única instancia del servicio para el proceso."""
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    scenario = create_default_scenario()
    risk_model = BayesianRiskModel(create_default_risk_context())

    core = HybridPlannerCoordinator(
        scenario=scenario,
        risk_model=risk_model,
        case_repository=CaseRepository(CBR_CASES_PATH),
        risk_weight=5.0,
        reuse_threshold=CBR_REUSE_THRESHOLD,
    )

    return EthicalHybridPlanner(
        core,
        supervisor=EthicsSupervisor(),
        audit_logger=AuditLogger(RUNTIME_DIR / "audit.jsonl"),
    )


def _validate_domain_constraints(request: PlanningRequest) -> None:
    scenario = create_default_scenario()
    named_positions = {
        "robot": request.robot.as_tuple(),
        "package": request.package.as_tuple(),
        "destination": request.destination.as_tuple(),
    }

    for name, position in named_positions.items():
        if not scenario.is_transitable(position):
            raise HTTPException(
                status_code=422,
                detail=f"La posición {name} {position} no es transitable.",
            )


def _serialize_result(
    result,
    memory_before: int,
    memory_after: int,
    initial_state: PlanningState,
    energy_assessment,
) -> PlanningResponse:
    planning = result.planning
    energy_summary = summarize_plan_energy(initial_state, planning.plan)

    scenario = create_default_scenario()
    risk_model = BayesianRiskModel(create_default_risk_context())
    route_explanation = explain_route_choice(
        initial_state=initial_state,
        selected_plan=planning.plan,
        scenario=scenario,
        risk_model=risk_model,
        risk_weight=5.0,
    )

    steps = tuple(
        PlanStepResponse(
            index=index,
            action=transition.action.action_type.value,
            transition_risk=risk_model.estimate_transition(transition).combined_risk,
            blockage_probability=risk_model.estimate_transition(transition).blockage_probability,
            movement_failure_probability=risk_model.estimate_transition(transition).movement_failure_probability,
            origin=transition.before.robot_position,
            destination=transition.after.robot_position,
            battery_before=transition.before.battery,
            battery_after=transition.after.battery,
            preconditions=transition.preconditions,
            add_effects=transition.add_effects,
            del_effects=transition.del_effects,
        )
        for index, transition in enumerate(planning.plan, start=1)
    )

    learned_case_id = planning.trace.retained_case_id
    learning_occurred = memory_after > memory_before and learned_case_id is not None

    if learning_occurred:
        learning_message = (
            f"CBR aprendió un nuevo caso: {learned_case_id}. "
            f"Memoria {memory_before} → {memory_after} casos."
        )
    elif planning.trace.retrieved_case_id is not None:
        learning_message = (
            f"CBR recuperó {planning.trace.retrieved_case_id} "
            "como experiencia previa; no se añadió un caso nuevo."
        )
    else:
        learning_message = "No se produjo una actualización de la memoria CBR."

    reasoning_phases = (
        "CBR: recuperar experiencia previa",
        "RBS: validar reglas operativas",
        "STRIPS/A*: construir y buscar el plan",
        "Bayes: estimar riesgo de transición",
        "Ética: clasificar riesgo y supervisión",
        "CBR: revisar y retener experiencia exitosa",
    )

    return PlanningResponse(
        version=__version__,
        goal_reached=planning.goal_reached,
        route_reason=route_explanation.reason,
        route_differs_from_shortest=route_explanation.differs,
        shortest_route=route_explanation.baseline.move_cells,
        selected_route=route_explanation.selected.move_cells,
        shortest_moves=route_explanation.baseline.moves,
        selected_moves=route_explanation.selected.moves,
        shortest_risk=route_explanation.baseline.total_risk,
        selected_risk=route_explanation.selected.total_risk,
        shortest_adjusted_cost=route_explanation.baseline.risk_adjusted_cost,
        selected_adjusted_cost=route_explanation.selected.risk_adjusted_cost,
        avoided_high_risk_cells=route_explanation.avoided_high_risk_cells,
        energy_message=energy_assessment.message,
        direct_moves_required=energy_assessment.direct_moves_required,
        moves_to_recharge=energy_assessment.moves_to_recharge,
        recharge_needed=energy_assessment.recharge_needed,
        recharge_reachable=energy_assessment.recharge_reachable,
        recharge_used=energy_summary.recharge_used,
        recharge_count=energy_summary.recharge_count,
        final_battery=energy_summary.final_battery,
        minimum_battery=energy_summary.minimum_battery,
        cbr_memory_before=memory_before,
        cbr_memory_after=memory_after,
        learned_case_id=learned_case_id,
        learning_occurred=learning_occurred,
        learning_message=learning_message,
        reasoning_phases=reasoning_phases,
        risk_level=result.ethics.risk_level.value,
        supervision=result.ethics.supervision.value,
        total_cost=planning.metrics.total_cost,
        total_risk=planning.metrics.total_risk,
        actions_count=planning.metrics.actions_count,
        expanded_states=planning.metrics.expanded_states,
        generated_states=planning.metrics.generated_states,
        retrieved_case_id=planning.trace.retrieved_case_id,
        similarity=planning.trace.similarity,
        activated_rules=planning.trace.activated_rules,
        rule_severity=planning.trace.rule_severity,
        retained_case_id=planning.trace.retained_case_id,
        explanation=result.explanation.explanation,
        plan=steps,
    )



def _case_to_response(case) -> CBRCaseResponse:
    return CBRCaseResponse(
        case_id=case.case_id,
        robot_start=case.robot_start,
        package_start=case.package_start,
        destination=case.package_destination,
        battery=case.battery,
        actions_count=len(case.action_types),
        action_types=case.action_types,
        total_cost=case.total_cost,
        total_risk=case.total_risk,
        success=case.success,
    )


def _cbr_memory_response() -> CBRMemoryResponse:
    repository = CaseRepository(CBR_CASES_PATH)
    cases = repository.load()
    weights = CBR_SIMILARITY_WEIGHTS

    return CBRMemoryResponse(
        version=__version__,
        persistence="data/runtime/cases.json",
        reuse_threshold=CBR_REUSE_THRESHOLD,
        weights={
            "robot_start": weights.robot_start,
            "package_start": weights.package_start,
            "destination": weights.destination,
            "battery": weights.battery,
            "obstacles": weights.obstacles,
        },
        count=len(cases),
        cases=tuple(_case_to_response(case) for case in cases),
    )


def create_app() -> FastAPI:
    """Crea la aplicación HTTP."""
    app = FastAPI(
        title="Agenda Robota Planificator Hybridus",
        version=__version__,
        description=(
            "API para planificación híbrida con CBR, reglas, STRIPS, "
            "A*, heurísticas, Bayes y supervisión ética."
        ),
    )

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def dashboard() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.head("/", include_in_schema=False)
    def dashboard_head() -> None:
        """Health probe ligero para proveedores que consultan HEAD /."""
        return None


    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon.png")

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app": "Agenda Robota Planificator Hybridus",
            "version": __version__,
        }


    @app.get("/api/v1/memory")
    def memory() -> dict[str, int | str]:
        return {
            "status": "ok",
            "version": __version__,
            "cases": _cbr_memory_count(),
            "persistence": "data/runtime/cases.json",
        }

    @app.get("/api/v1/cases", response_model=CBRMemoryResponse)
    def cases() -> CBRMemoryResponse:
        """Lista los casos CBR retenidos y la configuración de similitud."""
        return _cbr_memory_response()

    @app.get("/api/v1/cases/{case_id}", response_model=CBRCaseResponse)
    def case_detail(case_id: str) -> CBRCaseResponse:
        """Consulta un caso concreto sin exponer acceso directo al JSON."""
        if not case_id.startswith("CASE-") or len(case_id) > 64:
            raise HTTPException(status_code=422, detail="case_id inválido.")

        repository = CaseRepository(CBR_CASES_PATH)
        for case in repository.load():
            if case.case_id == case_id:
                return _case_to_response(case)

        raise HTTPException(status_code=404, detail="Caso CBR no encontrado.")

    @app.post("/api/v1/plan", response_model=PlanningResponse)
    def plan(request: PlanningRequest) -> PlanningResponse:
        _validate_domain_constraints(request)
        memory_before = _cbr_memory_count()

        initial = PlanningState(
            robot_position=request.robot.as_tuple(),
            battery=request.battery,
            package_position=request.package.as_tuple(),
            package_destination=request.destination.as_tuple(),
        )

        scenario = create_default_scenario()

        try:
            energy_assessment = assess_initial_energy(initial, scenario)
            result = get_planner().plan(
                initial,
                retain_successful_case=request.retain_case,
            )
        except EnergyInfeasibleError as exc:
            logger.info("Plan energéticamente inviable: %s", exc)
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            logger.exception("Error al planificar")
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        memory_after = _cbr_memory_count()
        return _serialize_result(
            result,
            memory_before,
            memory_after,
            initial,
            energy_assessment,
        )

    return app


app = create_app()
