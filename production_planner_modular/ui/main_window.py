from __future__ import annotations

import random
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QAction, QKeySequence, QTextOption
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QSplitter,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ..algorithms import ALGORITHMS
from ..file_reader import read_matrix_from_file
from ..core.constants import APP_NAME
from ..core.results import ScheduleResult
from ..core.settings import AppSettings
from ..utils import fmt_sequence, validate_matrix
from .analytics import BIDialog, GanttDialog


class GenerateDataDialog(QDialog):
    """Диалог генерации случайной матрицы."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.setWindowTitle("Генерация случайных данных")
        self.resize(300, 200)

        layout = QVBoxLayout(self)

        row_layout = QHBoxLayout()
        row_layout.addWidget(QLabel("Деталей:"))
        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(3, 100)
        self.rows_spin.setValue(8)
        row_layout.addWidget(self.rows_spin)
        layout.addLayout(row_layout)

        col_layout = QHBoxLayout()
        col_layout.addWidget(QLabel("Станков:"))
        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(3, 100)
        self.cols_spin.setValue(6)
        col_layout.addWidget(self.cols_spin)
        layout.addLayout(col_layout)

        min_layout = QHBoxLayout()
        min_layout.addWidget(QLabel("Min значение:"))
        self.min_spin = QSpinBox()
        self.min_spin.setRange(0, 10000)
        self.min_spin.setValue(1)
        min_layout.addWidget(self.min_spin)
        layout.addLayout(min_layout)

        max_layout = QHBoxLayout()
        max_layout.addWidget(QLabel("Max значение:"))
        self.max_spin = QSpinBox()
        self.max_spin.setRange(0, 10000)
        self.max_spin.setValue(10)
        max_layout.addWidget(self.max_spin)
        layout.addLayout(max_layout)

        button_layout = QHBoxLayout()
        generate_button = QPushButton("Сгенерировать")
        generate_button.clicked.connect(self.accept)

        cancel_button = QPushButton("Отмена")
        cancel_button.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(generate_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

    def get_values(self) -> dict[str, int]:
        """Возвращает выбранные параметры генерации."""
        return {
            "rows": self.rows_spin.value(),
            "cols": self.cols_spin.value(),
            "min_val": self.min_spin.value(),
            "max_val": self.max_spin.value(),
        }


class BIChartsCanvas(FigureCanvas):
    """Холст для BI-графиков на главном окне."""

    def __init__(self, width: int = 5, height: int = 8, dpi: int = 100) -> None:
        self.figure = Figure(figsize=(width, height), dpi=dpi, layout="constrained")
        super().__init__(self.figure)

    def draw_bi_charts(self, result: ScheduleResult) -> None:
        """Строит краткие BI-графики по последнему результату."""
        self.figure.clear()

        machine_indexes = list(range(1, len(result.machine_idle_original) + 1))

        idle_axis = self.figure.add_subplot(211)
        idle_axis.bar(
            [index - 0.2 for index in machine_indexes],
            result.machine_idle_original,
            width=0.4,
            label="До",
        )
        idle_axis.bar(
            [index + 0.2 for index in machine_indexes],
            result.machine_idle_optimized,
            width=0.4,
            label="После",
        )
        idle_axis.set_title("Простой оборудования")
        idle_axis.set_xlabel("Станок")
        idle_axis.set_ylabel("Время")
        idle_axis.legend()

        ratio_axis = self.figure.add_subplot(212)
        machine_count = len(result.machine_idle_optimized)
        total_time = result.optimized_makespan * machine_count
        total_idle = sum(result.machine_idle_optimized)
        total_busy = total_time - total_idle

        ratio_axis.pie(
            [total_busy, total_idle],
            labels=["Работа", "Простой"],
            autopct="%1.1f%%",
            startangle=90,
            colors=["#228B22", "#DC143C"],
        )
        ratio_axis.set_title("Доля работы и простоя")

        self.draw_idle()


class MatrixTable(QTableWidget):
    """Таблица ввода матрицы длительностей обработки."""

    def __init__(self) -> None:
        super().__init__(8, 6)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.verticalHeader().setDefaultSectionSize(28)
        self.refresh_headers()

    def refresh_headers(self) -> None:
        """Обновляет подписи строк и столбцов."""
        self.setHorizontalHeaderLabels([str(index + 1) for index in range(self.columnCount())])
        self.setVerticalHeaderLabels([f"Деталь {index + 1}" for index in range(self.rowCount())])

    def set_dimensions(self, rows: int, cols: int) -> None:
        """Изменяет размер таблицы."""
        self.setRowCount(rows)
        self.setColumnCount(cols)
        self.refresh_headers()

    def set_matrix(self, matrix: list[list[int]]) -> None:
        """Заполняет таблицу данными матрицы."""
        self.set_dimensions(len(matrix), len(matrix[0]))
        for row_index, row in enumerate(matrix):
            for col_index, value in enumerate(row):
                self.setItem(row_index, col_index, QTableWidgetItem(str(value)))

    def matrix(self) -> list[list[int]]:
        """
        Считывает матрицу из таблицы.

        Пустые ячейки интерпретируются как 0.
        Полностью пустые строки не включаются в результат.
        """
        row_count = self.rowCount()
        col_count = self.columnCount()
        matrix: list[list[int]] = []

        for row_index in range(row_count):
            row: list[int] = []
            row_has_data = False

            for col_index in range(col_count):
                item = self.item(row_index, col_index)
                text = item.text().strip() if item and item.text() else ""

                if not text:
                    row.append(0)
                    continue

                row_has_data = True
                row.append(int(text))

            if row_has_data:
                matrix.append(row)

        validate_matrix(matrix)
        return matrix


class MainWindow(QMainWindow):
    """Главное окно приложения оперативно-календарного планирования."""

    def __init__(self) -> None:
        super().__init__()

        self.settings = AppSettings.load()
        self.current_result: ScheduleResult | None = None
        self.current_file: str | None = None

        self.setWindowTitle(APP_NAME)
        self.resize(1400, 800)

        self.setup_ui()

    def setup_ui(self) -> None:
        """Создаёт и размещает элементы интерфейса."""
        self._build_actions()
        self._build_toolbar()

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(6, 6, 6, 6)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root_layout.addWidget(splitter)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        algorithm_box = QGroupBox("Алгоритм")
        algorithm_layout = QVBoxLayout(algorithm_box)

        self.algo_group = QButtonGroup(self)

        self.rb_johnson = QRadioButton("Метод Джонсона")
        self.cb_johnson = QComboBox()
        self.cb_johnson.addItems([f"Вариант {index}" for index in range(1, 6)])

        johnson_layout = QVBoxLayout()
        johnson_layout.addWidget(self.rb_johnson)
        johnson_layout.addWidget(self.cb_johnson)

        self.rb_petrov = QRadioButton("Метод Петрова-Соколицина")
        self.cb_petrov = QComboBox()
        self.cb_petrov.addItems([f"Вариант {index}" for index in range(1, 4)])

        petrov_layout = QVBoxLayout()
        petrov_layout.addWidget(self.rb_petrov)
        petrov_layout.addWidget(self.cb_petrov)

        for radio_button in (self.rb_johnson, self.rb_petrov):
            self.algo_group.addButton(radio_button)

        self.rb_johnson.setChecked(True)

        def update_algorithm_controls() -> None:
            self.cb_johnson.setEnabled(self.rb_johnson.isChecked())
            self.cb_petrov.setEnabled(self.rb_petrov.isChecked())

        self.rb_johnson.toggled.connect(update_algorithm_controls)
        self.rb_petrov.toggled.connect(update_algorithm_controls)
        update_algorithm_controls()

        algorithm_layout.addLayout(johnson_layout)
        algorithm_layout.addSpacing(10)
        algorithm_layout.addLayout(petrov_layout)
        algorithm_layout.addSpacing(10)
        left_layout.addWidget(algorithm_box)

        control_layout = QHBoxLayout()

        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(3, 100)
        self.rows_spin.setValue(8)

        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(3, 100)
        self.cols_spin.setValue(6)

        resize_button = QPushButton("Применить размер")
        resize_button.clicked.connect(self.resize_matrix)

        generate_button = QPushButton("Генерация данных")
        generate_button.clicked.connect(self.generate_data)

        run_button = QPushButton("Запуск")
        run_button.clicked.connect(self.run_algorithm)
        run_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-weight: bold;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #42A5F5;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)

        control_layout.addWidget(generate_button)
        control_layout.addWidget(QLabel("Детали:"))
        control_layout.addWidget(self.rows_spin)
        control_layout.addWidget(QLabel("Станки:"))
        control_layout.addWidget(self.cols_spin)
        control_layout.addWidget(resize_button)
        control_layout.addWidget(run_button)
        control_layout.addStretch()

        left_layout.addLayout(control_layout)

        self.table = MatrixTable()
        left_layout.addWidget(self.table, 1)

        result_box = QGroupBox("Результат расчёта")
        result_layout = QVBoxLayout(result_box)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setWordWrapMode(QTextOption.WrapMode.NoWrap)

        result_layout.addWidget(self.output)
        left_layout.addWidget(result_box, 1)

        bi_button = QPushButton("BI-анализ")
        bi_button.setFixedHeight(40)
        bi_button.clicked.connect(self.show_bi)
        bi_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-weight: bold;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #42A5F5;
            }
            QPushButton:pressed {
                background-color: #1565C0;
            }
        """)
        left_layout.addWidget(bi_button)

        splitter.addWidget(left_panel)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.bi_charts = BIChartsCanvas(width=5, height=8)
        right_layout.addWidget(self.bi_charts)

        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([800, 500])

    def _build_actions(self) -> None:
        """Создаёт действия панели инструментов."""
        style = self.style()

        self.act_open = QAction("Загрузить из файла", self)
        self.act_open.triggered.connect(self.open_file)

        self.act_save = QAction(
            style.standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton),
            "Сохранить матрицу",
            self,
        )
        self.act_save.setShortcut(QKeySequence.StandardKey.Save)

        self.act_run = QAction(
            style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay),
            "Расчёт",
            self,
        )
        self.act_run.triggered.connect(self.run_algorithm)

        self.act_gantt = QAction("Диаграмма Ганта", self)
        self.act_gantt.triggered.connect(self.show_gantt)
        self.act_gantt.setEnabled(False)

        self.act_fill_random = QAction("Заполнить случайно...", self)
        self.act_fill_random.triggered.connect(self.fill_random)

        self.act_bi = QAction("BI-анализ", self)
        self.act_bi.triggered.connect(self.show_bi)

        self.act_about = QAction("О программе", self)

    def _build_toolbar(self) -> None:
        """Создаёт верхнюю панель инструментов."""
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(24, 24))
        self.addToolBar(toolbar)

        for action in (self.act_open, self.act_gantt):
            toolbar.addAction(action)

    def selected_algorithm_key(self) -> str:
        """Возвращает ключ выбранного пользователем алгоритма."""
        if self.rb_petrov.isChecked():
            return f"petrov_{self.cb_petrov.currentIndex() + 1}"
        return f"johnson_{self.cb_johnson.currentIndex() + 1}"

    def resize_matrix(self) -> None:
        """Изменяет размер таблицы по выбранным значениям."""
        self.table.set_dimensions(self.rows_spin.value(), self.cols_spin.value())

    def matrix(self) -> list[list[int]]:
        """Возвращает матрицу из таблицы."""
        return self.table.matrix()

    def set_matrix(self, matrix: list[list[int]]) -> None:
        """Устанавливает матрицу в таблицу и синхронизирует размеры."""
        self.table.set_matrix(matrix)
        self.rows_spin.setValue(len(matrix))
        self.cols_spin.setValue(len(matrix[0]))

    def open_file(self) -> None:
        """Открывает матрицу из файла."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Открыть файл",
            "",
            "Матрицы (*.txt *.xls *.xlsx)",
        )
        if not path:
            return

        try:
            matrix = read_matrix_from_file(path)
            self.set_matrix(matrix)
            self.current_file = path
            self.current_result = None
            self.output.clear()
            self.act_gantt.setEnabled(False)
        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, f"Не удалось открыть файл:\n{exc}")

    def save_report(self) -> None:
        """Сохраняет текст текущего отчёта в файл."""
        if not self.output.toPlainText().strip():
            QMessageBox.information(self, APP_NAME, "Сначала выполните расчёт.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчёт",
            "report.txt",
            "TXT (*.txt)",
        )
        if not path:
            return

        if not path.lower().endswith(".txt"):
            path += ".txt"

        Path(path).write_text(self.output.toPlainText(), encoding="utf-8")
        QMessageBox.information(self, APP_NAME, "Отчёт сохранён.")

    def fill_random(self) -> None:
        """Заполняет таблицу случайными значениями из настроек."""
        row_count = self.rows_spin.value()
        col_count = self.cols_spin.value()

        min_value = self.settings.general.random_min
        max_value = self.settings.general.random_max
        if min_value > max_value:
            min_value, max_value = max_value, min_value

        matrix = [
            [random.randint(min_value, max_value) for _ in range(col_count)]
            for _ in range(row_count)
        ]
        self.set_matrix(matrix)

    def run_algorithm(self) -> None:
        """Запускает выбранный алгоритм и отображает результат."""
        try:
            matrix = self.matrix()
            validate_matrix(matrix)
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, f"Проверь данные:\n{exc}")
            return

        algorithm_key = self.selected_algorithm_key()

        try:
            result = ALGORITHMS.get(algorithm_key)(matrix, self.settings)
        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, f"Ошибка расчёта:\n{exc}")
            return

        self.current_result = result

        if self.settings.general.disable_output:
            summary = [
                result.method_name,
                f"Последовательность: {fmt_sequence(result.sequence)}",
                f"Цикл до: {result.base_makespan}",
                f"Цикл после: {result.optimized_makespan}",
                f"Время расчёта: {result.elapsed_ms} мс",
            ]
            self.output.setPlainText("\n".join(summary))
        else:
            self.output.setPlainText(result.report)

        self.act_gantt.setEnabled(True)
        self.bi_charts.draw_bi_charts(result)

    def show_gantt(self) -> None:
        """Открывает окно диаграммы Ганта."""
        if self.current_result is None:
            QMessageBox.information(self, APP_NAME, "Сначала выполните расчёт.")
            return

        dialog = GanttDialog(self, self.matrix(), self.current_result, self.settings)
        dialog.exec()

    def show_bi(self) -> None:
        """Открывает окно BI-анализа."""
        if self.current_result is None:
            QMessageBox.warning(self, "BI-анализ", "Сначала выполните расчёт.")
            return

        dialog = BIDialog(self, self.current_result)
        dialog.exec()

    def generate_data(self) -> None:
        """Открывает окно генерации случайной матрицы."""
        dialog = GenerateDataDialog(self)
        if not dialog.exec():
            return

        values = dialog.get_values()
        row_count = values["rows"]
        col_count = values["cols"]
        min_value = values["min_val"]
        max_value = values["max_val"]

        if min_value > max_value:
            min_value, max_value = max_value, min_value

        matrix = [
            [random.randint(min_value, max_value) for _ in range(col_count)]
            for _ in range(row_count)
        ]
        self.set_matrix(matrix)
