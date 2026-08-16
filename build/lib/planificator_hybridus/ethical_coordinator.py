"""Capa ética y explicable sobre el coordinador híbrido."""

from __future__ import annotations

from dataclasses import dataclass

from .coordinator import HybridPlannerCoordinator, HybridPlanningResult
from .domain import PlanningState
from .ethics import (
    AuditLogger,
    AuditRecord,
    EthicsAssessment,
    EthicsSupervisor,
    ExplanationReport,
    ExplanationService,
)


@dataclass(frozen=True, slots=True)
class EthicalPlanningResult:
    """Resultado del planificador con supervisión y explicación."""

    planning: HybridPlanningResult
    ethics: EthicsAssessment
    explanation: ExplanationReport
    audit: AuditRecord | None


class EthicalHybridPlanner:
    """Ejecuta planificación híbrida y añade evaluación ética."""

    def __init__(
        self,
        planner: HybridPlannerCoordinator,
        *,
        supervisor: EthicsSupervisor | None = None,
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self._planner = planner
        self._supervisor = supervisor or EthicsSupervisor()
        self._audit_logger = audit_logger

    def plan(
        self,
        initial_state: PlanningState,
        *,
        retain_successful_case: bool = True,
        retained_case_id: str | None = None,
        max_expanded_states: int = 10_000,
    ) -> EthicalPlanningResult:
        planning = self._planner.plan(
            initial_state,
            retain_successful_case=retain_successful_case,
            retained_case_id=retained_case_id,
            max_expanded_states=max_expanded_states,
        )

        assessment = self._supervisor.assess(planning)
        explanation = ExplanationService.build(
            planning,
            assessment,
        )

        audit = None
        if self._audit_logger is not None:
            audit = self._audit_logger.append(
                planning,
                assessment,
            )

        return EthicalPlanningResult(
            planning=planning,
            ethics=assessment,
            explanation=explanation,
            audit=audit,
        )
