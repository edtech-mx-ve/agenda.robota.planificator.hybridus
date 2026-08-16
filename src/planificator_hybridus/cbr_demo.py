"""Demostración Sprint 4: ciclo CBR sobre el planificador existente."""

from __future__ import annotations

import logging
from pathlib import Path
import tempfile

from .astar import astar_plan
from .bayesian import BayesianRiskModel, create_default_risk_context
from .cbr import (
    CBRReasoner,
    CaseRepository,
    build_query,
)
from .domain import PlanningState
from .heuristics import logistics_heuristic
from .risk import RiskAwareCost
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
    """Genera una experiencia, la retiene y luego la recupera."""
    scenario = create_default_scenario()
    model = BayesianRiskModel(create_default_risk_context())
    risk_cost = RiskAwareCost(model=model, risk_weight=5.0)

    historical_state = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    new_problem = PlanningState(
        robot_position=(0, 1),
        battery=65,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with tempfile.TemporaryDirectory() as tmp:
        repository = CaseRepository(Path(tmp) / "cases.json")
        reasoner = CBRReasoner(repository, reuse_threshold=0.70)

        historical_plan = astar_plan(
            historical_state,
            scenario,
            logistics_heuristic,
            transition_cost=risk_cost,
        )
        historical_risk = _total_risk(model, historical_plan.plan)

        retained = reasoner.retain(
            initial_state=historical_state,
            scenario=scenario,
            plan=historical_plan.plan,
            total_cost=historical_plan.total_cost,
            total_risk=historical_risk,
            success=True,
            case_id="CASE-DEMO-001",
        )

        logger.info("=== RETAIN ===")
        logger.info("Caso almacenado: %s", retained.case_id)
        logger.info("Costo: %.3f", retained.total_cost)
        logger.info("Riesgo: %.3f", retained.total_risk)

        query = build_query(new_problem, scenario)
        retrieved = reasoner.retrieve(query, scenario, top_k=1)

        logger.info("=== RETRIEVE ===")
        if not retrieved:
            logger.info("No se recuperaron casos.")
            return

        best = retrieved[0]
        logger.info("Caso recuperado: %s", best.case.case_id)
        logger.info("Similitud: %.3f", best.similarity)

        assessment = reasoner.reuse(best, query, scenario)

        logger.info("=== REUSE ===")
        logger.info("Reutilizable: %s", assessment.reusable)
        logger.info(
            "Secuencia histórica sugerida: %s",
            assessment.suggested_action_types,
        )
        if assessment.reasons:
            logger.info("Observaciones: %s", assessment.reasons)

        new_plan = astar_plan(
            new_problem,
            scenario,
            logistics_heuristic,
            transition_cost=risk_cost,
        )
        new_risk = _total_risk(model, new_plan.plan)

        approved, notes = reasoner.revise(
            plan_success=new_plan.final_state.delivered,
            total_cost=new_plan.total_cost,
            total_risk=new_risk,
        )

        logger.info("=== REVISE ===")
        logger.info("Resultado aprobado: %s", approved)
        logger.info("Notas: %s", notes or ("sin observaciones",))

        second = reasoner.retain(
            initial_state=new_problem,
            scenario=scenario,
            plan=new_plan.plan,
            total_cost=new_plan.total_cost,
            total_risk=new_risk,
            success=approved,
            case_id="CASE-DEMO-002",
        )

        logger.info("=== RETAIN NUEVO CASO ===")
        logger.info("Caso almacenado: %s", second.case_id)
        logger.info("Casos totales: %d", len(repository.load()))


if __name__ == "__main__":
    main()
