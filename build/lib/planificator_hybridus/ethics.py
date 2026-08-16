"""Ética operativa, explicabilidad y supervisión humana.

Sprint 7 convierte el punto ético del proyecto en capacidades verificables:

- clasificación de riesgo;
- decisión de supervisión humana;
- explicación consolidada;
- auditoría estructurada de cada planificación.

No intenta resolver toda la ética de IA. Implementa controles académicos
concretos de transparencia, trazabilidad y supervisión.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import json
from datetime import datetime, timezone

from .coordinator import HybridPlanningResult


class RiskLevel(str, Enum):
    """Nivel operativo de riesgo."""

    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class SupervisionDecision(str, Enum):
    """Resultado de la política de supervisión."""

    AUTO_APPROVED = "AUTO_APPROVED"
    WARNING = "WARNING"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"


@dataclass(frozen=True, slots=True)
class EthicsPolicy:
    """Umbrales configurables de riesgo acumulado."""

    moderate_threshold: float = 0.50
    high_threshold: float = 0.90
    critical_threshold: float = 1.20

    def __post_init__(self) -> None:
        if not (
            0 <= self.moderate_threshold
            < self.high_threshold
            < self.critical_threshold
        ):
            raise ValueError(
                "Los umbrales deben cumplir: "
                "0 <= moderate < high < critical."
            )


@dataclass(frozen=True, slots=True)
class EthicsAssessment:
    """Evaluación ética-operativa de una planificación."""

    risk_level: RiskLevel
    supervision: SupervisionDecision
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExplanationReport:
    """Explicación consolidada del resultado del planificador."""

    goal_reached: bool
    plan_actions: int
    total_cost: float
    total_risk: float
    retrieved_case_id: str | None
    similarity: float | None
    activated_rules: tuple[str, ...]
    rule_severity: str | None
    knowledge_message: str
    risk_level: str
    supervision: str
    explanation: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AuditRecord:
    """Registro estructurado para auditoría."""

    timestamp_utc: str
    goal_reached: bool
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
    risk_level: str
    supervision: str


class EthicsSupervisor:
    """Clasifica riesgo y determina supervisión humana."""

    def __init__(self, policy: EthicsPolicy | None = None) -> None:
        self._policy = policy or EthicsPolicy()

    def assess(self, result: HybridPlanningResult) -> EthicsAssessment:
        """Evalúa riesgo, reglas y éxito del plan."""
        risk = result.metrics.total_risk
        reasons: list[str] = []

        if not result.goal_reached:
            reasons.append("El plan no alcanzó la meta.")
            return EthicsAssessment(
                risk_level=RiskLevel.CRITICAL,
                supervision=SupervisionDecision.HUMAN_REVIEW_REQUIRED,
                reasons=tuple(reasons),
            )

        if risk >= self._policy.critical_threshold:
            risk_level = RiskLevel.CRITICAL
            supervision = SupervisionDecision.HUMAN_REVIEW_REQUIRED
            reasons.append(
                "El riesgo acumulado supera el umbral crítico."
            )
        elif risk >= self._policy.high_threshold:
            risk_level = RiskLevel.HIGH
            supervision = SupervisionDecision.HUMAN_REVIEW_REQUIRED
            reasons.append(
                "El riesgo acumulado supera el umbral alto."
            )
        elif risk >= self._policy.moderate_threshold:
            risk_level = RiskLevel.MODERATE
            supervision = SupervisionDecision.WARNING
            reasons.append(
                "El riesgo acumulado requiere advertencia operativa."
            )
        else:
            risk_level = RiskLevel.LOW
            supervision = SupervisionDecision.AUTO_APPROVED
            reasons.append(
                "El riesgo acumulado está dentro del rango automático."
            )

        if result.trace.rule_severity == "REJECT":
            supervision = SupervisionDecision.HUMAN_REVIEW_REQUIRED
            reasons.append(
                "El sistema basado en reglas emitió una decisión REJECT."
            )
        elif result.trace.rule_severity == "ADAPT":
            if supervision is SupervisionDecision.AUTO_APPROVED:
                supervision = SupervisionDecision.WARNING
            reasons.append(
                "El sistema basado en reglas exige adaptación."
            )

        return EthicsAssessment(
            risk_level=risk_level,
            supervision=supervision,
            reasons=tuple(reasons),
        )


class ExplanationService:
    """Genera explicaciones legibles y trazables."""

    @staticmethod
    def build(
        result: HybridPlanningResult,
        assessment: EthicsAssessment,
    ) -> ExplanationReport:
        explanation: list[str] = []

        if result.trace.retrieved_case_id:
            explanation.append(
                f"Se recuperó el caso {result.trace.retrieved_case_id} "
                f"con similitud "
                f"{(result.trace.similarity or 0.0):.3f}."
            )
        else:
            explanation.append(
                "No existía un caso previo utilizable; "
                "el problema se resolvió desde cero."
            )

        if result.trace.activated_rules:
            explanation.append(
                "Reglas activadas: "
                + ", ".join(result.trace.activated_rules)
                + "."
            )
        else:
            explanation.append(
                "No se activaron reglas restrictivas."
            )

        explanation.append(
            f"El plan contiene {result.metrics.actions_count} acciones, "
            f"costo {result.metrics.total_cost:.3f} y "
            f"riesgo acumulado {result.metrics.total_risk:.3f}."
        )

        explanation.extend(assessment.reasons)

        return ExplanationReport(
            goal_reached=result.goal_reached,
            plan_actions=result.metrics.actions_count,
            total_cost=result.metrics.total_cost,
            total_risk=result.metrics.total_risk,
            retrieved_case_id=result.trace.retrieved_case_id,
            similarity=result.trace.similarity,
            activated_rules=result.trace.activated_rules,
            rule_severity=result.trace.rule_severity,
            knowledge_message=result.trace.knowledge_message,
            risk_level=assessment.risk_level.value,
            supervision=assessment.supervision.value,
            explanation=tuple(explanation),
        )


class AuditLogger:
    """Persistencia JSON Lines para trazabilidad de decisiones."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def append(
        self,
        result: HybridPlanningResult,
        assessment: EthicsAssessment,
    ) -> AuditRecord:
        record = AuditRecord(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            goal_reached=result.goal_reached,
            total_cost=result.metrics.total_cost,
            total_risk=result.metrics.total_risk,
            actions_count=result.metrics.actions_count,
            expanded_states=result.metrics.expanded_states,
            generated_states=result.metrics.generated_states,
            retrieved_case_id=result.trace.retrieved_case_id,
            similarity=result.trace.similarity,
            activated_rules=result.trace.activated_rules,
            rule_severity=result.trace.rule_severity,
            retained_case_id=result.trace.retained_case_id,
            risk_level=assessment.risk_level.value,
            supervision=assessment.supervision.value,
        )

        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(asdict(record), ensure_ascii=False)
                + "\n"
            )

        return record

    def load(self) -> tuple[AuditRecord, ...]:
        if not self._path.exists():
            return ()

        records: list[AuditRecord] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            records.append(
                AuditRecord(
                    timestamp_utc=item["timestamp_utc"],
                    goal_reached=bool(item["goal_reached"]),
                    total_cost=float(item["total_cost"]),
                    total_risk=float(item["total_risk"]),
                    actions_count=int(item["actions_count"]),
                    expanded_states=int(item["expanded_states"]),
                    generated_states=int(item["generated_states"]),
                    retrieved_case_id=item["retrieved_case_id"],
                    similarity=(
                        None
                        if item["similarity"] is None
                        else float(item["similarity"])
                    ),
                    activated_rules=tuple(item["activated_rules"]),
                    rule_severity=item["rule_severity"],
                    retained_case_id=item["retained_case_id"],
                    risk_level=item["risk_level"],
                    supervision=item["supervision"],
                )
            )

        return tuple(records)
