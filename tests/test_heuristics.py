from planificator_hybridus.domain import PlanningState
from planificator_hybridus.heuristics import logistics_heuristic, manhattan


def test_manhattan_distance():
    assert manhattan((0, 0), (5, 5)) == 10


def test_heuristic_is_zero_when_goal_reached():
    state = PlanningState(
        robot_position=(5, 5),
        battery=50,
        package_position=None,
        package_destination=(5, 5),
        delivered=True,
    )
    assert logistics_heuristic(state) == 0.0


def test_heuristic_before_pickup():
    state = PlanningState(
        robot_position=(0, 0),
        battery=50,
        package_position=(2, 2),
        package_destination=(5, 5),
    )
    # 4 movimientos al paquete + PICK_UP + 6 al destino + DELIVER
    assert logistics_heuristic(state) == 12.0


def test_heuristic_while_carrying():
    state = PlanningState(
        robot_position=(2, 2),
        battery=50,
        package_position=None,
        package_destination=(5, 5),
        carrying=True,
    )
    assert logistics_heuristic(state) == 7.0
