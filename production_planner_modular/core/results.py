from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ScheduleResult:
    """Результат выполнения алгоритма планирования."""

    method_name: str
    sequence: list[int]
    base_makespan: int
    optimized_makespan: int
    completion_original: list[list[int]]
    completion_optimized: list[list[int]]
    report: str
    elapsed_ms: int
    machine_idle_original: list[int]
    machine_idle_optimized: list[int]
    utilization_original: list[float]
    utilization_optimized: list[float]
    branch_nodes: int = 0
