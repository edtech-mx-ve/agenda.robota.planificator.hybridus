"""Integración del riesgo bayesiano con el costo de búsqueda."""

from __future__ import annotations

from dataclasses import dataclass

from .bayesian import BayesianRiskModel, RiskEstimate
from .domain import Transition


@dataclass(frozen=True, slots=True)
class RiskAwareCost:
    """Función de costo: costo base + lambda * riesgo."""

    model: BayesianRiskModel
    risk_weight: float = 5.0

    def __post_init__(self) -> None:
        if self.risk_weight < 0:
            raise ValueError("risk_weight no puede ser negativo.")

    def estimate(self, transition: Transition) -> RiskEstimate:
        """Devuelve el detalle probabilístico de la transición."""
        return self.model.estimate_transition(transition)

    def __call__(self, transition: Transition) -> float:
        """Calcula costo efectivo de una transición."""
        risk = self.estimate(transition).combined_risk
        return transition.action.cost + (self.risk_weight * risk)
