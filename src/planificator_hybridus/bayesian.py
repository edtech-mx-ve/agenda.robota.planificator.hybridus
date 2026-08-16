"""Red bayesiana discreta para estimar riesgo de movimiento.

Sprint 3 mantiene la red pequeña y transparente. La inferencia se realiza
directamente sobre tablas de probabilidad condicional (CPT) binarias, sin
dependencias externas, para que el razonamiento sea auditable y reproducible.

Estructura:

    Congestion ----\
                    > Blockage
    ZoneCondition -/

    BatteryLow ----\
                    > MovementFailure
    Carrying -------/

El riesgo combinado de una transición MOVE se calcula suponiendo independencia
condicional entre los eventos Blockage y MovementFailure dadas sus evidencias:

    P(riesgo) = 1 - (1 - P(Blockage)) * (1 - P(MovementFailure))
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .domain import PlanningState, Position, Transition, ActionType


class Congestion(str, Enum):
    """Nivel observado de congestión."""

    LOW = "low"
    HIGH = "high"


class ZoneCondition(str, Enum):
    """Condición observada de la zona de tránsito."""

    GOOD = "good"
    POOR = "poor"


@dataclass(frozen=True, slots=True)
class ZoneEvidence:
    """Evidencia observable asociada a una celda."""

    congestion: Congestion = Congestion.LOW
    condition: ZoneCondition = ZoneCondition.GOOD


@dataclass(frozen=True, slots=True)
class RiskEstimate:
    """Detalle probabilístico del riesgo de una transición."""

    blockage_probability: float
    movement_failure_probability: float
    combined_risk: float

    def __post_init__(self) -> None:
        for value in (
            self.blockage_probability,
            self.movement_failure_probability,
            self.combined_risk,
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError("Las probabilidades deben estar entre 0 y 1.")


@dataclass(frozen=True, slots=True)
class BayesianRiskContext:
    """Contexto de evidencia para las celdas del escenario."""

    zone_evidence: dict[Position, ZoneEvidence]

    def evidence_for(self, position: Position) -> ZoneEvidence:
        """Devuelve evidencia explícita o evidencia nominal por defecto."""
        return self.zone_evidence.get(position, ZoneEvidence())


class BayesianRiskModel:
    """Red bayesiana binaria y auditable para riesgo logístico."""

    # CPT P(Blockage=True | Congestion, ZoneCondition)
    _BLOCKAGE_CPT: dict[tuple[Congestion, ZoneCondition], float] = {
        (Congestion.LOW, ZoneCondition.GOOD): 0.03,
        (Congestion.LOW, ZoneCondition.POOR): 0.18,
        (Congestion.HIGH, ZoneCondition.GOOD): 0.42,
        (Congestion.HIGH, ZoneCondition.POOR): 0.82,
    }

    # CPT P(MovementFailure=True | BatteryLow, Carrying)
    _FAILURE_CPT: dict[tuple[bool, bool], float] = {
        (False, False): 0.01,
        (False, True): 0.04,
        (True, False): 0.18,
        (True, True): 0.35,
    }

    def __init__(self, context: BayesianRiskContext) -> None:
        self._context = context

    @staticmethod
    def _battery_is_low(state: PlanningState) -> bool:
        """Define evidencia BatteryLow con umbral operativo del 20 %."""
        return state.battery < 20

    def blockage_probability(self, position: Position) -> float:
        """Calcula P(Blockage=True | evidencia de la zona)."""
        evidence = self._context.evidence_for(position)
        return self._BLOCKAGE_CPT[(evidence.congestion, evidence.condition)]

    def movement_failure_probability(self, state: PlanningState) -> float:
        """Calcula P(MovementFailure=True | batería, carga)."""
        key = (self._battery_is_low(state), state.carrying)
        return self._FAILURE_CPT[key]

    def estimate_transition(self, transition: Transition) -> RiskEstimate:
        """Estima riesgo para una transición.

        PICK_UP, DELIVER y RECHARGE se consideran sin riesgo de desplazamiento
        en este sprint. MOVE usa evidencia de la celda de destino y del estado.
        """
        if transition.action.action_type is not ActionType.MOVE:
            return RiskEstimate(0.0, 0.0, 0.0)

        blockage = self.blockage_probability(transition.after.robot_position)
        failure = self.movement_failure_probability(transition.before)
        combined = 1.0 - ((1.0 - blockage) * (1.0 - failure))

        return RiskEstimate(
            blockage_probability=blockage,
            movement_failure_probability=failure,
            combined_risk=combined,
        )


def create_default_risk_context() -> BayesianRiskContext:
    """Crea evidencia probabilística del escenario académico Sprint 3.

    Se incluyen dos corredores de interés:
    - (3, 3): congestión alta y condición deficiente, riesgo elevado.
    - (4, 3): congestión alta pero condición buena, riesgo moderado.
    """
    return BayesianRiskContext(
        zone_evidence={
            (3, 3): ZoneEvidence(
                congestion=Congestion.HIGH,
                condition=ZoneCondition.POOR,
            ),
            (4, 3): ZoneEvidence(
                congestion=Congestion.HIGH,
                condition=ZoneCondition.GOOD,
            ),
        }
    )
