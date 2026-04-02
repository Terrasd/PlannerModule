from __future__ import annotations

from pathlib import Path

try:
    import pandas as pd
except Exception:
    pd = None

from .utils import validate_matrix


def parse_text_matrix(path: str) -> list[list[int]]:
    """Считывает матрицу из текстового файла."""
    file_text = Path(path).read_text(encoding="utf-8", errors="ignore")
    matrix: list[list[int]] = []

    for raw_line in file_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        values = [int(token) for token in line.replace(";", " ").replace(",", " ").split()]
        matrix.append(values)

    validate_matrix(matrix)
    return matrix


def parse_excel_matrix(path: str) -> list[list[int]]:
    """Считывает матрицу из Excel-файла."""
    if pd is None:
        raise RuntimeError(
            "Для чтения Excel нужен pandas. Установите: pip install pandas openpyxl xlrd"
        )

    dataframe = pd.read_excel(path, header=None)
    matrix: list[list[int]] = []

    for _, row in dataframe.iterrows():
        values = [int(value) for value in row.tolist() if not pd.isna(value)]
        if values:
            matrix.append(values)

    validate_matrix(matrix)
    return matrix


def read_matrix_from_file(path: str) -> list[list[int]]:
    """Считывает матрицу из файла .txt, .xls или .xlsx."""
    extension = Path(path).suffix.lower()

    if extension == ".txt":
        return parse_text_matrix(path)

    if extension in {".xls", ".xlsx"}:
        return parse_excel_matrix(path)

    raise ValueError("Поддерживаются только файлы .txt, .xls, .xlsx")
