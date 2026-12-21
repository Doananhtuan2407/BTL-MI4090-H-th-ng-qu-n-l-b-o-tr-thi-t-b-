"""Đọc cấu hình từ file settings.ini (không gán cứng đường dẫn trong code)."""
from __future__ import annotations

import configparser
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from maintenance.domain.exceptions import ConfigError

CONFIG_ENV_VAR = "MAINTENANCE_CONFIG"


@dataclass(frozen=True)
class AppConfig:
    """Các thông số cấu hình đã được kiểm tra và chuẩn hóa."""

    base_dir: Path
    data_dir: Path
    sample_dir: Path
    log_file: Path
    max_active_orders: int
    default_min_stock: int
    assignment_strategy: str


class ConfigLoader:
    """Tìm và đọc file cấu hình; thiếu file thì dùng giá trị mặc định."""

    DEFAULT_RELATIVE_PATH = Path("config") / "settings.ini"

    @staticmethod
    def get_base_dir() -> Path:
        """Thư mục chứa chương trình: cạnh file .exe khi đã đóng gói, hoặc thư mục gốc dự án."""
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve().parent
        return Path(__file__).resolve().parents[2]

    @classmethod
    def load(cls, config_path: Optional[str] = None, base_dir: Optional[Path] = None) -> AppConfig:
        base = Path(base_dir) if base_dir else cls.get_base_dir()
        path = Path(config_path or os.environ.get(CONFIG_ENV_VAR) or base / cls.DEFAULT_RELATIVE_PATH)
        parser = configparser.ConfigParser()
        if path.exists():
            try:
                parser.read(path, encoding="utf-8")
            except configparser.Error as exc:
                raise ConfigError(f"File cấu hình {path} bị lỗi cú pháp: {exc}") from exc
        try:
            return AppConfig(
                base_dir=base,
                data_dir=cls._resolve(base, parser.get("paths", "data_dir", fallback="data")),
                sample_dir=cls._resolve(base, parser.get("paths", "sample_dir", fallback="data/sample")),
                log_file=cls._resolve(base, parser.get("paths", "log_file", fallback="logs/maintenance.log")),
                max_active_orders=cls._positive(parser.getint("business", "max_active_orders", fallback=3), "max_active_orders"),
                default_min_stock=cls._non_negative(parser.getint("business", "default_min_stock", fallback=5), "default_min_stock"),
                assignment_strategy=parser.get("assignment", "strategy", fallback="specialty").strip(),
            )
        except ValueError as exc:
            raise ConfigError(f"Giá trị trong file cấu hình {path} không hợp lệ: {exc}") from exc

    @staticmethod
    def _resolve(base: Path, value: str) -> Path:
        candidate = Path(value.strip()).expanduser()
        return candidate if candidate.is_absolute() else (base / candidate)

    @staticmethod
    def _positive(value: int, name: str) -> int:
        if value <= 0:
            raise ValueError(f"{name} phải lớn hơn 0")
        return value

    @staticmethod
    def _non_negative(value: int, name: str) -> int:
        if value < 0:
            raise ValueError(f"{name} không được âm")
        return value
