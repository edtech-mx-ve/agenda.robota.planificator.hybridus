"""Demostración Sprint 8: evaluación comparativa P0/P1/P2/P3."""

from __future__ import annotations

import logging
from pathlib import Path

from .evaluation import BenchmarkRunner, save_csv, save_json


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Ejecuta benchmark y guarda evidencia experimental."""
    records = BenchmarkRunner().run()

    out_dir = Path("data") / "evaluation"
    csv_path = out_dir / "benchmark_results.csv"
    json_path = out_dir / "benchmark_results.json"

    save_csv(records, csv_path)
    save_json(records, json_path)

    logger.info(
        "%-19s %-18s %5s %8s %8s %8s %8s",
        "Escenario",
        "Planificador",
        "Acts",
        "Costo",
        "Riesgo",
        "Expand.",
        "ms",
    )

    for record in records:
        logger.info(
            "%-19s %-18s %5d %8.3f %8.3f %8d %8.3f",
            record.scenario,
            record.planner,
            record.actions,
            record.total_cost,
            record.total_risk,
            record.expanded_states,
            record.elapsed_ms,
        )

        if record.planner == "P3_HYBRID_FULL":
            logger.info(
                "  P3 | caso=%s | sim=%s | reglas=%s | supervisión=%s",
                record.retrieved_case_id,
                (
                    f"{record.similarity:.3f}"
                    if record.similarity is not None
                    else "N/A"
                ),
                record.activated_rules or ("ninguna",),
                record.supervision,
            )

    logger.info("CSV: %s", csv_path)
    logger.info("JSON: %s", json_path)
    logger.info("Registros generados: %d", len(records))


if __name__ == "__main__":
    main()
