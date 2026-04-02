from __future__ import annotations

from .core.results import ScheduleResult


def clone_matrix(matrix: list[list[int]]) -> list[list[int]]:
    return [row[:] for row in matrix]


def validate_matrix(matrix: list[list[int]]) -> None:
    if not matrix:
        raise ValueError("Матрица пустая.")
    row_len = len(matrix[0])
    if row_len == 0:
        raise ValueError("Матрица не содержит станков.")
    for row in matrix:
        if len(row) != row_len:
            raise ValueError("Все строки матрицы должны иметь одинаковую длину.")
        for v in row:
            if not isinstance(v, int) or v < 0:
                raise ValueError("Матрица должна содержать только неотрицательные целые числа.")


def require_machine_count(matrix: list[list[int]], min_count: int, method_name: str) -> None:
    if len(matrix[0]) < min_count:
        raise ValueError(f"Для метода «{method_name}» требуется минимум {min_count} станка(ов).")


def reorder_matrix(matrix: list[list[int]], sequence: list[int]) -> list[list[int]]:
    return [matrix[i][:] for i in sequence]


def completion_matrix(matrix: list[list[int]]) -> list[list[int]]:
    validate_matrix(matrix)
    n = len(matrix)
    m = len(matrix[0])
    c = [[0] * m for _ in range(n)]
    c[0][0] = matrix[0][0]
    for j in range(1, m):
        c[0][j] = c[0][j - 1] + matrix[0][j]
    for i in range(1, n):
        c[i][0] = c[i - 1][0] + matrix[i][0]
    for i in range(1, n):
        for j in range(1, m):
            c[i][j] = max(c[i - 1][j], c[i][j - 1]) + matrix[i][j]
    return c


def makespan(matrix: list[list[int]]) -> int:
    return completion_matrix(matrix)[-1][-1]


def operation_intervals(matrix: list[list[int]]) -> list[list[tuple[int, int]]]:
    c = completion_matrix(matrix)
    n = len(matrix)
    m = len(matrix[0])
    intervals = [[(0, 0)] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            end = c[i][j]
            start = end - matrix[i][j]
            intervals[i][j] = (start, end)
    return intervals


def machine_idle_times(matrix: list[list[int]]) -> tuple[list[int], list[float]]:
    c = completion_matrix(matrix)
    n = len(matrix)
    m = len(matrix[0])
    idle = [0] * m
    total = c[-1][-1]
    for j in range(m):
        busy = sum(matrix[i][j] for i in range(n))
        idle[j] = max(0, total - busy)
    util = [(sum(matrix[i][j] for i in range(n)) / total * 100.0) if total else 0.0 for j in range(m)]
    return idle, util


def fmt_sequence(sequence: list[int]) -> str:
    return " -> ".join(str(i + 1) for i in sequence)


def matrix_to_text(matrix: list[list[int]]) -> str:
    lines = []
    for idx, row in enumerate(matrix, start=1):
        lines.append(f"{idx} | " + " ".join(str(v) for v in row))
    return "\n".join(lines)


def calc_efficiency_percent(base_makespan: int, optimized_makespan: int) -> float:
    return (
        (base_makespan - optimized_makespan) / optimized_makespan * 100.0
        if optimized_makespan else 0.0
    )


def run_schedule_result(
    method_name: str,
    base_matrix: list[list[int]],
    sequence: list[int],
    report: str,
    elapsed_ms: int,
    branch_nodes: int = 0,
) -> ScheduleResult:
    orig_c = completion_matrix(base_matrix)
    opt_matrix = reorder_matrix(base_matrix, sequence)
    opt_c = completion_matrix(opt_matrix)
    base_idle, base_util = machine_idle_times(base_matrix)
    opt_idle, opt_util = machine_idle_times(opt_matrix)
    return ScheduleResult(
        method_name=method_name,
        sequence=sequence,
        base_makespan=orig_c[-1][-1],
        optimized_makespan=opt_c[-1][-1],
        completion_original=orig_c,
        completion_optimized=opt_c,
        report=report,
        elapsed_ms=elapsed_ms,
        machine_idle_original=base_idle,
        machine_idle_optimized=opt_idle,
        utilization_original=base_util,
        utilization_optimized=opt_util,
        branch_nodes=branch_nodes,
    )


def build_result_from_sequence(
    method_name: str,
    matrix: list[list[int]],
    sequence: list[int],
    log_lines: list[str],
    elapsed_ms: int,
    branch_nodes: int = 0,
) -> ScheduleResult:
    result = run_schedule_result(
        method_name=method_name,
        base_matrix=matrix,
        sequence=sequence,
        report="\n".join(log_lines),
        elapsed_ms=elapsed_ms,
        branch_nodes=branch_nodes,
    )
    return result
