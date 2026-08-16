"""Coordinador híbrido completo del planificador.

Integra en un único flujo operativo:

CBR + RBS + STRIPS + A* + heurística + red bayesiana.

El coordinador no duplica la lógica de cada módulo. Orquesta componentes
independientes y produce una traza consolidada y auditable.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .astar import SearchResult, astar_plan
from .bayesian import BayesianRiskModel
from .cbr import CBRReasoner, CaseRepository, build_query
from .cbr_rules import CBRRuleCoordinator, HybridKnowledgeDecision
from .domain import PlanningState, Transition
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
from .rules import RuleEngine, create_default_rule_engine
from .scenario import WarehouseScenario


@dataclass(frozen=True, slots=True)
class HybridPlanMetrics:
    """Métricas consolidadas de planificación."""

    total_cost: float
    total_risk: float
    actions_count: int
    expanded_states: int
    generated_states: int


@dataclass(frozen=True, slots=True)
class HybridPlanTrace:
    """Trazabilidad del conocimiento y las decisiones."""

    retrieved_case_id: str | None
    similarity: float | None
    guidance_available: bool
    knowledge_message: str
    activated_rules: tuple[str, ...]
    rule_severity: str | None
    retained_case_id: str | None


@dataclass(frozen=True, slots=True)
class HybridPlanningResult:
    """Resultado final del coordinador híbrido."""

    plan: tuple[Transition, ...]
    final_state: PlanningState
    metrics: HybridPlanMetrics
    trace: HybridPlanTrace

    @property
    def goal_reached(self) -> bool:
        return self.final_state.delivered


class HybridPlannerCoordinator:
    """Orquesta todo el pipeline de razonamiento híbrido."""

    def __init__(
        self,
        *,
        scenario: WarehouseScenario,
        risk_model: BayesianRiskModel,
        case_repository: CaseRepository,
        rule_engine: RuleEngine | None = None,
        risk_weight: float = 5.0,
        reuse_threshold: float = 0.70,
    ) -> None:
        if risk_weight < 0:
            raise ValueError("risk_weight no puede ser negativo.")

        self._scenario = scenario
        self._risk_model = risk_model
        self._repository = case_repository

        self._cbr = CBRReasoner(
            case_repository,
            reuse_threshold=reuse_threshold,
        )

        self._knowledge = CBRRuleCoordinator(
            self._cbr,
            rule_engine or create_default_rule_engine(),
        )

        self._risk_cost = RiskAwareCost(
            model=risk_model,
            risk_weight=risk_weight,
        )

    def _total_risk(self, plan: tuple[Transition, ...]) -> float:
        return sum(
            self._risk_model
            .estimate_transition(step)
            .combined_risk
            for step in plan
        )

    def _knowledge_decision(
        self,
        initial_state: PlanningState,
    ) -> HybridKnowledgeDecision:
        query = build_query(initial_state, self._scenario)
        return self._knowledge.evaluate(query, self._scenario)

    def plan(
        self,
        initial_state: PlanningState,
        *,
        retain_successful_case: bool = True,
        retained_case_id: str | None = None,
        max_expanded_states: int = 10_000,
    ) -> HybridPlanningResult:
        """Ejecuta el pipeline híbrido completo.

        Flujo:
        1. Consultar CBR.
        2. Validar conocimiento mediante reglas.
        3. Ejecutar STRIPS + A* + heurística + costo bayesiano.
        4. Evaluar riesgo total.
        5. Retener experiencia si el plan fue exitoso.
        """
        knowledge = self._knowledge_decision(initial_state)

        search: SearchResult = astar_plan(
            initial_state,
            self._scenario,
            logistics_heuristic,
            transition_cost=self._risk_cost,
            max_expanded_states=max_expanded_states,
        )

        total_risk = self._total_risk(search.plan)

        new_case_id: str | None = None
        if retain_successful_case and search.final_state.delivered:
            retained = self._cbr.retain(
                initial_state=initial_state,
                scenario=self._scenario,
                plan=search.plan,
                total_cost=search.total_cost,
                total_risk=total_risk,
                success=True,
                case_id=retained_case_id,
            )
            new_case_id = retained.case_id

        activated_rules: tuple[str, ...] = ()
        rule_severity: str | None = None

        if knowledge.rules is not None:
            activated_rules = tuple(
                result.rule_id
                for result in knowledge.rules.triggered_rules
            )
            rule_severity = knowledge.rules.severity.name

        return HybridPlanningResult(
            plan=search.plan,
            final_state=search.final_state,
            metrics=HybridPlanMetrics(
                total_cost=search.total_cost,
                total_risk=total_risk,
                actions_count=search.actions_count,
                expanded_states=search.expanded_states,
                generated_states=search.generated_states,
            ),
            trace=HybridPlanTrace(
                retrieved_case_id=(
                    knowledge.retrieved.case.case_id
                    if knowledge.retrieved is not None
                    else None
                ),
                similarity=(
                    knowledge.retrieved.similarity
                    if knowledge.retrieved is not None
                    else None
                ),
                guidance_available=knowledge.guidance_available,
                knowledge_message=knowledge.message,
                activated_rules=activated_rules,
                rule_severity=rule_severity,
                retained_case_id=new_case_id,
            ),
        )
