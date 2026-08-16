"""Sistema Basado en Reglas (RBS) para coordinar conocimiento CBR.

Sprint 5 introduce reglas explícitas, trazables y deterministas para decidir si
una experiencia recuperada por CBR puede:

- ACCEPT: reutilizarse como orientación;
- ADAPT: usarse solo después de adaptación/validación;
- REJECT: descartarse como referencia.

Las reglas no sustituyen STRIPS, A*, heurísticas ni Bayes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol

from .cbr import CaseQuery, RetrievedCase, ReuseAssessment


class RuleSeverity(IntEnum):
    """Severidad acumulativa de una decisión de reglas."""

    ACCEPT = 0
    ADAPT = 1
    REJECT = 2


@dataclass(frozen=True, slots=True)
class RuleContext:
    """Datos disponibles para las reglas de coordinación CBR-RBS."""

    query: CaseQuery
    retrieved: RetrievedCase
    reuse: ReuseAssessment


@dataclass(frozen=True, slots=True)
class RuleResult:
    """Resultado trazable de una regla."""

    rule_id: str
    triggered: bool
    severity: RuleSeverity
    message: str


@dataclass(frozen=True, slots=True)
class RuleDecision:
    """Decisión consolidada del motor de reglas."""

    severity: RuleSeverity
    results: tuple[RuleResult, ...]

    @property
    def accepted(self) -> bool:
        return self.severity is RuleSeverity.ACCEPT

    @property
    def requires_adaptation(self) -> bool:
        return self.severity is RuleSeverity.ADAPT

    @property
    def rejected(self) -> bool:
        return self.severity is RuleSeverity.REJECT

    @property
    def triggered_rules(self) -> tuple[RuleResult, ...]:
        return tuple(result for result in self.results if result.triggered)


class Rule(Protocol):
    """Interfaz común para reglas evaluables."""

    rule_id: str

    def evaluate(self, context: RuleContext) -> RuleResult:
        ...


@dataclass(frozen=True, slots=True)
class MinimumSimilarityRule:
    """Rechaza referencias con similitud por debajo del mínimo operativo."""

    minimum: float = 0.70
    rule_id: str = "R01_MIN_SIMILARITY"

    def __post_init__(self) -> None:
        if not 0.0 <= self.minimum <= 1.0:
            raise ValueError("minimum debe estar entre 0 y 1.")

    def evaluate(self, context: RuleContext) -> RuleResult:
        triggered = context.retrieved.similarity < self.minimum
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.REJECT if triggered else RuleSeverity.ACCEPT,
            message=(
                f"Similitud {context.retrieved.similarity:.3f} "
                f"{'<' if triggered else '>='} {self.minimum:.3f}."
            ),
        )


@dataclass(frozen=True, slots=True)
class CriticalBatteryRule:
    """Exige adaptación cuando la batería inicial está por debajo del umbral."""

    threshold: int = 20
    rule_id: str = "R02_CRITICAL_BATTERY"

    def __post_init__(self) -> None:
        if not 0 <= self.threshold <= 100:
            raise ValueError("threshold debe estar entre 0 y 100.")

    def evaluate(self, context: RuleContext) -> RuleResult:
        triggered = context.query.battery < self.threshold
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.ADAPT if triggered else RuleSeverity.ACCEPT,
            message=(
                "Batería crítica: priorizar recarga antes de reutilizar "
                "la experiencia."
                if triggered
                else "Batería dentro del rango operativo."
            ),
        )


@dataclass(frozen=True, slots=True)
class NewObstaclesRule:
    """Exige adaptación si aparecieron obstáculos no presentes en el caso."""

    rule_id: str = "R03_NEW_OBSTACLES"

    def evaluate(self, context: RuleContext) -> RuleResult:
        new_obstacles = (
            context.query.obstacles - context.retrieved.case.obstacles
        )
        triggered = bool(new_obstacles)
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.ADAPT if triggered else RuleSeverity.ACCEPT,
            message=(
                f"Obstáculos nuevos detectados: {sorted(new_obstacles)}."
                if triggered
                else "No existen obstáculos nuevos respecto del caso."
            ),
        )


@dataclass(frozen=True, slots=True)
class DestinationMismatchRule:
    """Exige adaptación cuando el objetivo actual difiere del histórico."""

    rule_id: str = "R04_DESTINATION_MISMATCH"

    def evaluate(self, context: RuleContext) -> RuleResult:
        triggered = (
            context.query.package_destination
            != context.retrieved.case.package_destination
        )
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.ADAPT if triggered else RuleSeverity.ACCEPT,
            message=(
                "El destino actual difiere del caso recuperado."
                if triggered
                else "El destino coincide con el caso recuperado."
            ),
        )


@dataclass(frozen=True, slots=True)
class HistoricalRiskRule:
    """Rechaza experiencias históricas cuyo riesgo excede el máximo."""

    maximum_risk: float = 1.20
    rule_id: str = "R05_HISTORICAL_RISK"

    def __post_init__(self) -> None:
        if self.maximum_risk < 0:
            raise ValueError("maximum_risk no puede ser negativo.")

    def evaluate(self, context: RuleContext) -> RuleResult:
        risk = context.retrieved.case.total_risk
        triggered = risk > self.maximum_risk
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.REJECT if triggered else RuleSeverity.ACCEPT,
            message=(
                f"Riesgo histórico {risk:.3f} "
                f"{'>' if triggered else '<='} {self.maximum_risk:.3f}."
            ),
        )


@dataclass(frozen=True, slots=True)
class FailedCaseRule:
    """Rechaza una experiencia histórica no exitosa."""

    rule_id: str = "R06_FAILED_CASE"

    def evaluate(self, context: RuleContext) -> RuleResult:
        triggered = not context.retrieved.case.success
        return RuleResult(
            rule_id=self.rule_id,
            triggered=triggered,
            severity=RuleSeverity.REJECT if triggered else RuleSeverity.ACCEPT,
            message=(
                "El caso histórico terminó en fallo."
                if triggered
                else "El caso histórico fue exitoso."
            ),
        )


class RuleEngine:
    """Evalúa reglas y consolida la severidad más restrictiva."""

    def __init__(self, rules: tuple[Rule, ...]) -> None:
        if not rules:
            raise ValueError("El motor de reglas requiere al menos una regla.")
        self._rules = rules

    def evaluate(self, context: RuleContext) -> RuleDecision:
        results = tuple(rule.evaluate(context) for rule in self._rules)
        severity = max(
            (result.severity for result in results if result.triggered),
            default=RuleSeverity.ACCEPT,
        )
        return RuleDecision(severity=severity, results=results)


def create_default_rule_engine() -> RuleEngine:
    """Construye el conjunto de reglas académico del Sprint 5."""
    return RuleEngine(
        rules=(
            MinimumSimilarityRule(minimum=0.70),
            CriticalBatteryRule(threshold=20),
            NewObstaclesRule(),
            DestinationMismatchRule(),
            HistoricalRiskRule(maximum_risk=1.20),
            FailedCaseRule(),
        )
    )
