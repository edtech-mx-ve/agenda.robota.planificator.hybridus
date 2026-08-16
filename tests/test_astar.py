import pytest

from planificator_hybridus.astar import (
    NoPlanFoundError,
    astar_plan,
)
from planificator_hybridus.domain import ActionType, PlanningState
from planificator_hybridus.heuristics import logistics_heuristic
from planificator_hybridus.scenario import WarehouseScenario, create_default_scenario


def test_astar_finds_complete_pickup_and_delivery_plan():
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(0, 0),
        battery=65,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = astar_plan(initial, scenario, logistics_heuristic)

    action_types = [step.action.action_type for step in result.plan]

    assert result.final_state.delivered is True
    assert ActionType.PICK_UP in action_types
    assert ActionType.DELIVER in action_types
    assert result.total_cost == len(result.plan)
    assert result.expanded_states > 0


def test_astar_returns_empty_plan_when_goal_is_already_satisfied():
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(5, 5),
        battery=50,
        package_position=None,
        package_destination=(5, 5),
        delivered=True,
    )

    result = astar_plan(initial, scenario, logistics_heuristic)

    assert result.plan == ()
    assert result.total_cost == 0.0
    assert result.expanded_states == 0


def test_astar_rejects_invalid_expansion_limit():
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(0, 0),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with pytest.raises(ValueError):
        astar_plan(
            initial,
            scenario,
            logistics_heuristic,
            max_expanded_states=0,
        )


def test_astar_reports_no_plan_when_robot_has_no_battery_and_no_recharge():
    scenario = WarehouseScenario(
        rows=6,
        cols=6,
        obstacles=frozenset(),
        recharge_station=(5, 5),
    )
    initial = PlanningState(
        robot_position=(0, 0),
        battery=0,
        package_position=(2, 2),
        package_destination=(5, 4),
    )

    with pytest.raises(NoPlanFoundError):
        astar_plan(initial, scenario, logistics_heuristic)
