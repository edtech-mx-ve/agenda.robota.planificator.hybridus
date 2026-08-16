"""Demostración Sprint 5: integración CBR + Sistema Basado en Reglas."""

from __future__ import annotations

import logging
from pathlib import Path
import tempfile

from .astar import astar_plan
from .bayesian import BayesianRiskModel, create_default_risk_context
from .cbr import CBRReasoner, CaseRepository, build_query
from .cbr_rules import CBRRuleCoordinator
from .domain import PlanningState
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
from .rules import create_default_rule_engine
from .scenario import create_default_scenario


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def _total_risk(model: BayesianRiskModel, plan) -> float:
    return sum(
        model.estimate_transition(step).combined_risk
        for step in plan
    )


def main() -> None:
    """Demuestra caso aceptado y caso que requiere adaptación."""
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    risk_cost = RiskAwareCost(model=model, risk_weight=5.0)

    historical = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with tempfile.TemporaryDirectory() as tmp:
        repo = CaseRepository(Path(tmp) / "cases.json")
        cbr = CBRReasoner(repo, reuse_threshold=0.70)

        historical_result = astar_plan(
            historical,
            scenario,
            logistics_heuristic,
            transition_cost=risk_cost,
        )

        cbr.retain(
            initial_state=historical,
            scenario=scenario,
            plan=historical_result.plan,
            total_cost=historical_result.total_cost,
            total_risk=_total_risk(model, historical_result.plan),
            success=True,
            case_id="CASE-RBS-001",
        )

        coordinator = CBRRuleCoordinator(
            cbr,
            create_default_rule_engine(),
        )

        normal_problem = PlanningState(
            robot_position=(0, 1),
            battery=65,
            package_position=(2, 2),
            package_destination=(5, 5),
        )

        normal = coordinator.evaluate(
            build_query(normal_problem, scenario),
            scenario,
        )

        logger.info("=== CASO 1: CONDICIONES NORMALES ===")
        logger.info(
            "Caso recuperado: %s",
            normal.retrieved.case.case_id if normal.retrieved else None,
        )
        logger.info(
            "Similitud: %.3f",
            normal.retrieved.similarity if normal.retrieved else 0.0,
        )
        logger.info("Guía disponible: %s", normal.guidance_available)
        logger.info("Decisión: %s", normal.message)
        if normal.rules:
            logger.info(
                "Reglas activadas: %s",
                tuple(
                    result.rule_id
                    for result in normal.rules.triggered_rules
                ) or ("ninguna",),
            )

        low_battery_problem = PlanningState(
            robot_position=(0, 1),
            battery=10,
            package_position=(2, 2),
            package_destination=(5, 5),
        )

        adapted = coordinator.evaluate(
            build_query(low_battery_problem, scenario),
            scenario,
        )

        logger.info("=== CASO 2: BATERÍA CRÍTICA ===")
        logger.info(
            "Caso recuperado: %s",
            adapted.retrieved.case.case_id if adapted.retrieved else None,
        )
        logger.info("Guía disponible: %s", adapted.guidance_available)
        logger.info("Decisión: %s", adapted.message)
        if adapted.rules:
            logger.info(
                "Severidad: %s",
                adapted.rules.severity.name,
            )
            for result in adapted.rules.triggered_rules:
                logger.info(
                    "%s | %s | %s",
                    result.rule_id,
                    result.severity.name,
                    result.message,
                )


if __name__ == "__main__":
    main()
