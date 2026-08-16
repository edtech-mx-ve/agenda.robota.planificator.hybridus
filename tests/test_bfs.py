import pytest

from planificator_hybridus.bfs import bfs_plan
from planificator_hybridus.domain import ActionType, PlanningState
from planificator_hybridus.scenario import create_default_scenario


def test_bfs_finds_complete_plan():
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = bfs_plan(initial, scenario)

    action_types = [step.action.action_type for step in result.plan]
    assert result.final_state.delivered is True
    assert ActionType.PICK_UP in action_types
    assert ActionType.DELIVER in action_types
    assert result.actions_count > 0


def test_bfs_rejects_invalid_limit():
    scenario = create_default_scenario()
    initial = PlanningState(
        robot_position=(0, 0),
        battery=70,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with pytest.raises(ValueError):
        bfs_plan(initial, scenario, max_expanded_states=0)
