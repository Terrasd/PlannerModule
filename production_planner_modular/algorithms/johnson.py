from __future__ import annotations

import time
from collections.abc import Callable

from ..core.results import ScheduleResult
from ..core.settings import AppSettings
from ..utils import (
    build_result_from_sequence,
    fmt_sequence,
    require_machine_count,
    validate_matrix,
)

JohnsonVariantBuilder = Callable[[list[list[int]]], tuple[list[int], list[int], str]]


def johnson_two_machine_sequence(first_machine_times: list[int], second_machine_times: list[int]) -> list[int]:
    """
    Строит последовательность по правилу Джонсона для двух машин.

    Возвращает порядок индексов деталей.
    """
    remaining_jobs = set(range(len(first_machine_times)))
    left_part: list[int] = []
    right_part: list[int] = []

    while remaining_jobs:
        chosen_job = -1
        chosen_side = 0
        chosen_value: int | None = None

        for job_index in remaining_jobs:
            first_time = first_machine_times[job_index]
            second_time = second_machine_times[job_index]

            current_min = min(first_time, second_time)
            current_side = 0 if first_time <= second_time else 1

            if (
                chosen_value is None
                or current_min < chosen_value
                or (current_min == chosen_value and job_index < chosen_job)
            ):
                chosen_value = current_min
                chosen_job = job_index
                chosen_side = current_side

        if chosen_side == 0:
            left_part.append(chosen_job)
        else:
            right_part.append(chosen_job)

        remaining_jobs.remove(chosen_job)

    return left_part + list(reversed(right_part))


def johnson_variant_1(matrix: list[list[int]]) -> tuple[list[int], list[int], str]:
    """Использует первый и последний станок."""
    first_group = [row[0] for row in matrix]
    second_group = [row[-1] for row in matrix]
    title = "Обобщение Джонсона 1 (по первому и последнему станку)"
    return first_group, second_group, title


def johnson_variant_2(matrix: list[list[int]]) -> tuple[list[int], list[int], str]:
    """Использует суммы первых двух и последних двух станков."""
    require_machine_count(matrix, 4, "Обобщение Джонсона 2")
    machine_count = len(matrix[0])

    first_group = [row[0] + row[1] for row in matrix]
    second_group = [row[machine_count - 2] + row[machine_count - 1] for row in matrix]
    title = "Обобщение Джонсона 2 (по первым двум и последним двум станкам)"
    return first_group, second_group, title


def johnson_variant_3(matrix: list[list[int]]) -> tuple[list[int], list[int], str]:
    """Использует суммы машин до и после середины."""
    require_machine_count(matrix, 3, "Обобщение Джонсона 3")
    machine_count = len(matrix[0])
    middle_index = machine_count // 2

    if machine_count % 2 == 0:
        first_group = [sum(row[:middle_index]) for row in matrix]
        second_group = [sum(row[middle_index:]) for row in matrix]
    else:
        first_group = [sum(row[: middle_index + 1]) for row in matrix]
        second_group = [sum(row[middle_index:]) for row in matrix]

    title = "Обобщение Джонсона 3 (по суммам до и после среднего станка)"
    return first_group, second_group, title


def johnson_variant_4(matrix: list[list[int]]) -> tuple[list[int], list[int], str]:
    """Использует минимумы из первой и последней трети станков."""
    require_machine_count(matrix, 3, "Обобщение Джонсона 4")
    machine_count = len(matrix[0])
    part_size = max(1, machine_count // 3)

    first_indexes = range(0, part_size)
    last_indexes = range(machine_count - part_size, machine_count)

    first_group = [min(row[index] for index in first_indexes) for row in matrix]
    second_group = [min(row[index] for index in last_indexes) for row in matrix]
    title = "Обобщение Джонсона 4 (по минимуму в первой и последней трети)"
    return first_group, second_group, title


def johnson_variant_5(matrix: list[list[int]]) -> tuple[list[int], list[int], str]:
    """Использует суммы из первой и последней трети станков."""
    require_machine_count(matrix, 3, "Обобщение Джонсона 5")
    machine_count = len(matrix[0])
    part_size = max(1, machine_count // 3)

    first_indexes = range(0, part_size)
    last_indexes = range(machine_count - part_size, machine_count)

    first_group = [sum(row[index] for index in first_indexes) for row in matrix]
    second_group = [sum(row[index] for index in last_indexes) for row in matrix]
    title = "Обобщение Джонсона 5 (по суммам первой и последней трети)"
    return first_group, second_group, title


def run_johnson_generalization(
    matrix: list[list[int]],
    settings: AppSettings,
    variant_builder: JohnsonVariantBuilder,
) -> ScheduleResult:
    """
    Запускает выбранный вариант обобщения Джонсона
    и строит итоговый результат расчёта.
    """
    del settings

    start_time = time.perf_counter()
    validate_matrix(matrix)

    first_machine_times, second_machine_times, method_name = variant_builder(matrix)
    sequence = johnson_two_machine_sequence(first_machine_times, second_machine_times)

    elapsed_ms = int((time.perf_counter() - start_time) * 1000)
    log_lines = [
        method_name,
        "",
        f"Последовательность запуска деталей: {fmt_sequence(sequence)}",
    ]
    return build_result_from_sequence(method_name, matrix, sequence, log_lines, elapsed_ms)


def algorithm_johnson_1(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 1-й вариант метода Джонсона."""
    return run_johnson_generalization(matrix, settings, johnson_variant_1)


def algorithm_johnson_2(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 2-й вариант метода Джонсона."""
    return run_johnson_generalization(matrix, settings, johnson_variant_2)


def algorithm_johnson_3(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 3-й вариант метода Джонсона."""
    return run_johnson_generalization(matrix, settings, johnson_variant_3)


def algorithm_johnson_4(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 4-й вариант метода Джонсона."""
    return run_johnson_generalization(matrix, settings, johnson_variant_4)


def algorithm_johnson_5(matrix: list[list[int]], settings: AppSettings) -> ScheduleResult:
    """Запускает 5-й вариант метода Джонсона."""
    return run_johnson_generalization(matrix, settings, johnson_variant_5)
