import pytest

from planificator_hybridus.domain import PlanningState
from planificator_hybridus.scenario import create_default_scenario
from planificator_hybridus.strips import (
    ActionNotApplicableError,
    deliver,
    move,
    pick_up,
    recharge,
    successors,
)


@pytest.fixture
def scenario():
    return create_default_scenario()


def test_move_changes_position_and_consumes_battery(scenario):
    state = PlanningState(
        robot_position=(0, 0),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    transition = move(state, (0, 1), scenario)

    assert transition.after.robot_position == (0, 1)
    assert transition.after.battery == 49
    assert state.robot_position == (0, 0)


def test_move_rejects_obstacle(scenario):
    state = PlanningState(
        robot_position=(0, 2),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with pytest.raises(ActionNotApplicableError):
        move(state, (0, 3), scenario)


def test_pick_up_package():
    state = PlanningState(
        robot_position=(2, 2),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    transition = pick_up(state)

    assert transition.after.carrying is True
    assert transition.after.package_position is None


def test_cannot_pick_up_from_other_cell():
    state = PlanningState(
        robot_position=(0, 0),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    with pytest.raises(ActionNotApplicableError):
        pick_up(state)


def test_deliver_package():
    state = PlanningState(
        robot_position=(5, 5),
        battery=30,
        package_position=None,
        package_destination=(5, 5),
        carrying=True,
    )

    transition = deliver(state)

    assert transition.after.delivered is True
    assert transition.after.carrying is False


def test_recharge(scenario):
    state = PlanningState(
        robot_position=(5, 0),
        battery=10,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    transition = recharge(state, scenario)

    assert transition.after.battery == 100


def test_successors_do_not_modify_original_state(scenario):
    state = PlanningState(
        robot_position=(0, 0),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = successors(state, scenario)

    assert result
    assert state.robot_position == (0, 0)
    assert state.battery == 50


def test_successors_include_pick_up_when_applicable(scenario):
    state = PlanningState(
        robot_position=(2, 2),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )

    result = successors(state, scenario)

    assert any(t.action.action_type.value == "pick_up" for t in result)
