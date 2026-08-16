"""Definición y validación del almacén 6x6."""

from __future__ import annotations

from dataclasses import dataclass

from .domain import Position


@dataclass(frozen=True, slots=True)
class WarehouseScenario:
    """Configuración estática del almacén."""

    rows: int
    cols: int
    obstacles: frozenset[Position]
    recharge_station: Position

    def __post_init__(self) -> None:
        """Valida dimensiones, obstáculos y estación."""
        if self.rows <= 0 or self.cols <= 0:
            raise ValueError("Las dimensiones deben ser positivas.")

        if not self.contains(self.recharge_station):
            raise ValueError("La estación de recarga está fuera del escenario.")

        for obstacle in self.obstacles:
            if not self.contains(obstacle):
                raise ValueError(f"Obstáculo fuera del escenario: {obstacle}.")

        if self.recharge_station in self.obstacles:
            raise ValueError(
                "La estación de recarga no puede ser un obstáculo."
            )

    def contains(self, position: Position) -> bool:
        """Indica si una posición pertenece al tablero."""
        row, column = position
        return 0 <= row < self.rows and 0 <= column < self.cols

    def is_transitable(self, position: Position) -> bool:
        """Comprueba límites y obstáculos."""
        return self.contains(position) and position not in self.obstacles

    def neighbors(self, position: Position) -> tuple[Position, ...]:
        """Devuelve vecinos ortogonales transitables."""
        if not self.contains(position):
            raise ValueError(f"Posición inválida: {position}.")

        row, column = position
        candidates = (
            (row - 1, column),
            (row + 1, column),
            (row, column - 1),
            (row, column + 1),
        )

        return tuple(
            candidate
            for candidate in candidates
            if self.is_transitable(candidate)
        )


def create_default_scenario() -> WarehouseScenario:
    """Construye el escenario académico inicial 6x6."""
    return WarehouseScenario(
        rows=6,
        cols=6,
        obstacles=frozenset(
            {
                (0, 3),
                (1, 1),
                (2, 3),
                (3, 0),
                (3, 4),
                (4, 2),
            }
        ),
        recharge_station=(5, 0),
    )
