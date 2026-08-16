"""Coordinación explícita entre CBR y Sistema Basado en Reglas."""

from __future__ import annotations

from dataclasses import dataclass

from .cbr import (
    CBRReasoner,
    CaseQuery,
    RetrievedCase,
    ReuseAssessment,
)
from .rules import RuleContext, RuleDecision, RuleEngine
from .scenario import WarehouseScenario


@dataclass(frozen=True, slots=True)
class HybridKnowledgeDecision:
    """Resultado de integrar CBR y RBS para un problema."""

    retrieved: RetrievedCase | None
    reuse: ReuseAssessment | None
    rules: RuleDecision | None
    guidance_available: bool
    message: str


class CBRRuleCoordinator:
    """Orquesta recuperación CBR y validación por reglas."""

    def __init__(
        self,
        cbr: CBRReasoner,
        rules: RuleEngine,
    ) -> None:
        self._cbr = cbr
        self._rules = rules

    def evaluate(
        self,
        query: CaseQuery,
        scenario: WarehouseScenario,
    ) -> HybridKnowledgeDecision:
        """Recupera el mejor caso y lo somete a reglas explícitas."""
        retrieved = self._cbr.retrieve(
            query,
            scenario,
            top_k=1,
            successful_only=False,
        )

        if not retrieved:
            return HybridKnowledgeDecision(
                retrieved=None,
                reuse=None,
                rules=None,
                guidance_available=False,
                message=(
                    "No existen casos previos; el planificador debe resolver "
                    "el problema desde cero."
                ),
            )

        best = retrieved[0]
        reuse = self._cbr.reuse(best, query, scenario)

        rule_decision = self._rules.evaluate(
            RuleContext(
                query=query,
                retrieved=best,
                reuse=reuse,
            )
        )

        if rule_decision.rejected:
            return HybridKnowledgeDecision(
                retrieved=best,
                reuse=reuse,
                rules=rule_decision,
                guidance_available=False,
                message=(
                    "El caso recuperado fue rechazado por el sistema "
                    "basado en reglas."
                ),
            )

        if rule_decision.requires_adaptation:
            return HybridKnowledgeDecision(
                retrieved=best,
                reuse=reuse,
                rules=rule_decision,
                guidance_available=True,
                message=(
                    "El caso puede utilizarse como referencia, pero requiere "
                    "adaptación y validación mediante STRIPS/A*."
                ),
            )

        return HybridKnowledgeDecision(
            retrieved=best,
            reuse=reuse,
            rules=rule_decision,
            guidance_available=True,
            message=(
                "El caso puede utilizarse como orientación; el plan final "
                "debe seguir siendo validado por el planificador."
            ),
        )
