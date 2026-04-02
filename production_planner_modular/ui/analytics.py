from __future__ import annotations

import random

import matplotlib
matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtGui import QTextOption
from PyQt6.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.results import ScheduleResult
from ..core.settings import AppSettings
from ..utils import fmt_sequence, operation_intervals, reorder_matrix


def build_pastel_palette(count: int) -> list[tuple[float, float, float]]:
    """Строит фиксированную палитру пастельных цветов для деталей."""
    generator = random.Random(42)
    palette: list[tuple[float, float, float]] = []

    for _ in range(count):
        base_color = [generator.random() for _ in range(3)]
        pastel_color = tuple((channel + 1.0) / 2 for channel in base_color)
        palette.append(pastel_color)

    return palette


class PlotCanvas(FigureCanvas):
    """Холст Matplotlib для встраивания диаграмм в PyQt."""

    def __init__(self, width: int = 8, height: int = 5, dpi: int = 100) -> None:
        self.figure = Figure(figsize=(width, height), dpi=dpi, layout="constrained")
        super().__init__(self.figure)


class GanttDialog(QDialog):
    """Окно отображения диаграммы Ганта для рассчитанного расписания."""

    def __init__(
        self,
        parent: QWidget,
        base_matrix: list[list[int]],
        result: ScheduleResult,
        settings: AppSettings,
    ) -> None:
        super().__init__(parent)

        self.base_matrix = base_matrix
        self.result = result
        self.settings = settings

        self.setWindowTitle("Диаграмма Ганта")
        self.resize(1100, 700)

        layout = QVBoxLayout(self)
        self.canvas = PlotCanvas(width=12, height=8, dpi=100)
        layout.addWidget(self.canvas)

        self.draw_chart()

    def draw_chart(self) -> None:
        """Рисует диаграмму Ганта для оптимизированной последовательности."""
        figure = self.canvas.figure
        figure.clear()
        axis = figure.add_subplot(111)

        sequence = self.result.sequence
        ordered_matrix = reorder_matrix(self.base_matrix, sequence)
        intervals = operation_intervals(ordered_matrix)

        job_count = len(self.base_matrix)
        machine_count = len(self.base_matrix[0])
        colors = build_pastel_palette(job_count)

        gap = max(0.2, self.settings.gantt.block_spacing / 20.0)
        row_height = 0.8

        y_positions: list[float] = []
        current_y = 0.0
        for _ in range(machine_count):
            y_positions.append(current_y)
            current_y += row_height + gap

        for row_index, job_index in enumerate(sequence):
            for machine_index in range(machine_count):
                start, end = intervals[row_index][machine_index]
                y_position = y_positions[machine_index]

                axis.broken_barh(
                    [(start, end - start)],
                    (y_position, row_height),
                    facecolors=colors[job_index],
                    edgecolors="black",
                )

                label = str(job_index + 1)
                if self.settings.gantt.show_durations:
                    label += f" ({end - start})"

                axis.text(
                    start + (end - start) / 2,
                    y_position + row_height / 2,
                    label,
                    ha="center",
                    va="center",
                    fontsize=8,
                )

        axis.set_yticks([y + row_height / 2 for y in y_positions])
        axis.set_yticklabels([f"Станок {index + 1}" for index in range(machine_count)])
        axis.set_xlabel("Время")
        axis.set_title(self.result.method_name)
        axis.grid(True, axis="x", linestyle="--", alpha=0.4)
        axis.invert_yaxis()

        self.canvas.draw_idle()


class BIDialog(QDialog):
    """Окно BI-анализа с краткой сводкой и таблицами сравнения."""

    def __init__(self, parent: QWidget, result: ScheduleResult | None) -> None:
        super().__init__(parent)

        self.setWindowTitle("BI-анализ")
        self.resize(900, 700)

        layout = QVBoxLayout(self)

        if result is None:
            layout.addWidget(QLabel("Сначала выполните расчёт."))
            return

        summary = QPlainTextEdit()
        summary.setReadOnly(True)
        summary.setWordWrapMode(QTextOption.WrapMode.NoWrap)
        summary.setFixedHeight(140)
        summary.setPlainText(build_bi_summary_text(result))
        layout.addWidget(summary)

        idle_label = QLabel("Простои оборудования")
        layout.addWidget(idle_label)
        layout.addWidget(
            build_comparison_table(
                machine_count=len(result.machine_idle_original),
                before_values=result.machine_idle_original,
                after_values=result.machine_idle_optimized,
                value_formatter=lambda value: str(value),
            )
        )

        utilization_label = QLabel("Загрузка оборудования")
        layout.addWidget(utilization_label)
        layout.addWidget(
            build_comparison_table(
                machine_count=len(result.utilization_original),
                before_values=result.utilization_original,
                after_values=result.utilization_optimized,
                value_formatter=lambda value: f"{value:.2f}%",
            )
        )


def build_bi_summary_text(result: ScheduleResult) -> str:
    """Формирует краткую текстовую сводку по результату оптимизации."""
    reduction = result.base_makespan - result.optimized_makespan
    reduction_percent = (
        reduction / result.base_makespan * 100
        if result.base_makespan
        else 0.0
    )

    lines = [
        f"Метод: {result.method_name}",
        f"Последовательность: {fmt_sequence(result.sequence)}",
        f"Цикл до оптимизации: {result.base_makespan}",
        f"Цикл после оптимизации: {result.optimized_makespan}",
        f"Сокращение цикла: {reduction_percent:.2f}%",
    ]
    return "\n".join(lines)


def build_comparison_table(
    machine_count: int,
    before_values: list[int] | list[float],
    after_values: list[int] | list[float],
    value_formatter,
) -> QTableWidget:
    """Создаёт таблицу сравнения показателей до и после оптимизации."""
    table = QTableWidget(machine_count, 3)
    table.setHorizontalHeaderLabels(["Станок", "До", "После"])
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    for index in range(machine_count):
        table.setItem(index, 0, QTableWidgetItem(f"Станок {index + 1}"))
        table.setItem(index, 1, QTableWidgetItem(value_formatter(before_values[index])))
        table.setItem(index, 2, QTableWidgetItem(value_formatter(after_values[index])))

    table.resizeRowsToContents()
    return table
