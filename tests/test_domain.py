import pytest

from planificator_hybridus.domain import PlanningState


def test_battery_must_be_in_valid_range():
    with pytest.raises(ValueError):
        PlanningState(
            robot_position=(0, 0),
            battery=101,
            package_position=(2, 2),
            package_destination=(5, 5),
        )


def test_carrying_state_requires_package_without_independent_position():
    with pytest.raises(ValueError):
        PlanningState(
            robot_position=(0, 0),
            battery=50,
            package_position=(2, 2),
            package_destination=(5, 5),
            carrying=True,
        )
