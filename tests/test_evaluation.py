from pathlib import Path

from planificator_hybridus.evaluation import (
    BenchmarkRunner,
    BenchmarkScenario,
    save_csv,
    save_json,
)
from planificator_hybridus.domain import PlanningState


def _single_scenario():
    return (
        BenchmarkScenario(
            name="test",
            state=PlanningState(
                robot_position=(0, 0),
                battery=70,
                package_position=(2, 2),
                package_destination=(5, 5),
            ),
        ),
    )


def test_benchmark_runs_four_planners():
    records = BenchmarkRunner().run(_single_scenario())

    assert len(records) == 4
    assert {record.planner for record in records} == {
        "P0_STRIPS_BFS",
        "P1_STRIPS_ASTAR",
        "P2_ASTAR_BAYES",
        "P3_HYBRID_FULL",
    }
    assert all(record.goal_reached for record in records)


def test_p2_reduces_risk_against_p1_on_reference_scenario():
    records = BenchmarkRunner().run(_single_scenario())
    by_planner = {record.planner: record for record in records}

    assert (
        by_planner["P2_ASTAR_BAYES"].total_risk
        < by_planner["P1_STRIPS_ASTAR"].total_risk
    )


def test_benchmark_exports_csv_and_json(tmp_path: Path):
    records = BenchmarkRunner().run(_single_scenario())

    csv_path = tmp_path / "results.csv"
    json_path = tmp_path / "results.json"

    save_csv(records, csv_path)
    save_json(records, json_path)

    assert csv_path.exists()
    assert json_path.exists()
    assert "P0_STRIPS_BFS" in csv_path.read_text(encoding="utf-8")
    assert "P3_HYBRID_FULL" in json_path.read_text(encoding="utf-8")
