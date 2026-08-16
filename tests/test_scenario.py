import pytest

from planificator_hybridus.scenario import (
    WarehouseScenario,
    create_default_scenario,
)


def test_default_scenario_is_6x6():
    scenario = create_default_scenario()
    assert scenario.rows == 6
    assert scenario.cols == 6


def test_obstacle_is_not_transitable():
    scenario = create_default_scenario()
    assert scenario.is_transitable((0, 3)) is False


def test_neighbors_are_orthogonal_and_transitable():
    scenario = create_default_scenario()
    assert set(scenario.neighbors((0, 0))) == {(1, 0), (0, 1)}


def test_recharge_station_cannot_be_obstacle():
    with pytest.raises(ValueError):
        WarehouseScenario(
            rows=6,
            cols=6,
            obstacles=frozenset({(5, 0)}),
            recharge_station=(5, 0),
        )
