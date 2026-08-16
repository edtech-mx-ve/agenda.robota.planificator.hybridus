import pytest

from planificator_hybridus.cbr import (
    CaseQuery,
    PlanningCase,
    RetrievedCase,
    ReuseAssessment,
)
from planificator_hybridus.rules import (
    CriticalBatteryRule,
    HistoricalRiskRule,
    MinimumSimilarityRule,
    NewObstaclesRule,
    RuleContext,
    RuleEngine,
    RuleSeverity,
)


def _case(*, risk=0.2, obstacles=frozenset(), success=True):
    return PlanningCase(
        case_id="C1",
        robot_start=(0, 0),
        package_start=(1, 1),
        package_destination=(5, 5),
        battery=70,
        obstacles=obstacles,
        action_types=("move", "pick_up", "deliver"),
        total_cost=10.0,
        total_risk=risk,
        success=success,
    )


def _context(
    *,
    similarity=0.9,
    battery=70,
    query_obstacles=frozenset(),
    case_obstacles=frozenset(),
    risk=0.2,
):
    case = _case(risk=risk, obstacles=case_obstacles)
    retrieved = RetrievedCase(case=case, similarity=similarity)
    query = CaseQuery(
        robot_start=(0, 0),
        package_start=(1, 1),
        package_destination=(5, 5),
        battery=battery,
        obstacles=query_obstacles,
    )
    reuse = ReuseAssessment(
        case_id=case.case_id,
        similarity=similarity,
        reusable=True,
        reasons=(),
        suggested_action_types=case.action_types,
    )
    return RuleContext(query=query, retrieved=retrieved, reuse=reuse)


def test_low_similarity_rule_rejects():
    result = MinimumSimilarityRule(0.70).evaluate(
        _context(similarity=0.50)
    )
    assert result.triggered is True
    assert result.severity is RuleSeverity.REJECT


def test_low_battery_requires_adaptation():
    result = CriticalBatteryRule(20).evaluate(
        _context(battery=10)
    )
    assert result.triggered is True
    assert result.severity is RuleSeverity.ADAPT


def test_new_obstacle_requires_adaptation():
    result = NewObstaclesRule().evaluate(
        _context(
            query_obstacles=frozenset({(2, 2)}),
            case_obstacles=frozenset(),
        )
    )
    assert result.triggered is True
    assert result.severity is RuleSeverity.ADAPT


def test_high_historical_risk_rejects():
    result = HistoricalRiskRule(maximum_risk=1.0).evaluate(
        _context(risk=1.5)
    )
    assert result.triggered is True
    assert result.severity is RuleSeverity.REJECT


def test_engine_uses_most_restrictive_triggered_rule():
    engine = RuleEngine(
        (
            CriticalBatteryRule(20),
            MinimumSimilarityRule(0.70),
        )
    )
    decision = engine.evaluate(
        _context(similarity=0.5, battery=10)
    )
    assert decision.severity is RuleSeverity.REJECT
    assert decision.rejected is True


def test_rule_engine_requires_rules():
    with pytest.raises(ValueError):
        RuleEngine(())
