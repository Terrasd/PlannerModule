from __future__ import annotations

import time

from ..core.results import ScheduleResult
from ..core.settings import AppSettings
from ..utils import (
    build_result_from_sequence,
    fmt_sequence,
    require_machine_count,
    validate_matrix,
)


def petrov_sequences(
    matrix: list[list[int]],
) -> tuple[list[int], list[int], list[int], list[int], list[int], list[int]]:
    """
    Строит набор вспомогательных метрик и три варианта последовательностей
    для методов Петрова-Соколицина.
    """
    job_count = len(matrix)

    first_sums = [sum(row[1:]) for row in matrix]
    second_sums = [sum(row[:-1]) for row in matrix]
    differences = [left - right for left, right in zip(first_sums, second_sums)]

    sequence_1 = sorted(range(job_count), key=lambda index: (-first_sums[index], index))
    sequence_2 = sorted(range(job_count), key=lambda index: (second_sums[index], index))
    sequence_3 = sorted(range(job_count), key=lambda index: (-differences[index], index))

    return first_sums, second_sums, differences, sequence_1, sequence_2, sequence_3


def run_petrov_variant(matrix: list[list[int]], settings: AppSettings, variant_index: int) -> ScheduleResult:
    """Запускает выбранный вариант метода Петрова-Соколицина."""
    del settings

    start_time = time.perf_counter()
    validate_matrix(matrix)
    require_machine_count(matrix, 3, f"Метод Петрова-Соколицина {variant_index}")

    _, _, _, sequence_1, sequence_2, sequence_3 = petrov_sequences(matrix)

    variant_map = {
        1: ("Метод Петрова-Соколицина 1", sequence_1, "Убывание первой суммы"),
        2: ("Метод Петрова-Соколицина 2", sequence_2, "Возрастание второй суммы"),
        3: ("Метод Петрова-Соколицина 3", sequence_3, "Убывание разности"),
    }

    method_name, sequence, rule_name = variant_map[variant_index]
    elapsed_ms = int((time.perf_counter() - start_time) * 1000)

    log_lines = [
        method_name,
        rule_name,
        "",
        f"Последовательность запуска деталей: {fmt_sequence(sequence)}",
    ]
    return build_result_from_sequence(method_name, matrix, sequence, log_lines, elapsed_ms)


def algorithm_petrov_1(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 1-й вариант метода Петрова-Соколицина."""
    return run_petrov_variant(matrix, settings, 1)


def algorithm_petrov_2(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 2-й вариант метода Петрова-Соколицина."""
    return run_petrov_variant(matrix, settings, 2)


def algorithm_petrov_3(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 3-й вариант метода Петрова-Соколицина."""
    return run_petrov_variant(matrix, settings, 3)
