from __future__ import annotations

from collections.abc import Callable

from ..core.results import ScheduleResult
from ..core.settings import AppSettings

AlgorithmHandler = Callable[[list[list[int]], AppSettings], ScheduleResult]


class AlgorithmRegistry:
    """Хранилище зарегистрированных алгоритмов планирования."""

    def __init__(self) -> None:
        self._algorithms: dict[str, AlgorithmHandler] = {}

    def register(self, key: str, handler: AlgorithmHandler) -> None:
        """Регистрирует алгоритм по строковому ключу."""
        self._algorithms[key] = handler

    def get(self, key: str) -> AlgorithmHandler:
        """Возвращает алгоритм по ключу."""
        return self._algorithms[key]

    def keys(self):
        """Возвращает набор зарегистрированных ключей."""
        return self._algorithms.keys()
