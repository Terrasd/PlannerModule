from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from .constants import SETTINGS_FILE


@dataclass
class GeneralSettings:
    """Общие настройки приложения."""

    disable_output: bool = False
    verbose_report: bool = True
    file_ratio_check: int = 4
    random_min: int = 2
    random_max: int = 10


@dataclass
class GanttSettings:
    """Настройки отображения диаграммы Ганта."""

    show_durations: bool = False
    color_mode: str = "random"
    brightness: int = 25
    scale_height: bool = False
    block_spacing: int = 10


@dataclass
class AppSettings:
    """Корневой объект со всеми настройками приложения."""

    general: GeneralSettings | None = None
    gantt: GanttSettings | None = None

    def __post_init__(self) -> None:
        """Подставляет настройки по умолчанию для пустых секций."""
        if self.general is None:
            self.general = GeneralSettings()
        if self.gantt is None:
            self.gantt = GanttSettings()

    @classmethod
    def load(cls) -> "AppSettings":
        """Загружает настройки из файла или возвращает значения по умолчанию."""
        if SETTINGS_FILE.exists():
            try:
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                return cls(
                    general=GeneralSettings(**data.get("general", {})),
                    gantt=GanttSettings(**data.get("gantt", {})),
                )
            except Exception:
                pass
        return cls()

    def save(self) -> None:
        """Сохраняет текущие настройки в JSON-файл."""
        SETTINGS_FILE.write_text(
            json.dumps(
                {
                    "general": asdict(self.general),
                    "gantt": asdict(self.gantt),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
