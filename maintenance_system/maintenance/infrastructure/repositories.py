"""Cài đặt kho lưu trữ: trong bộ nhớ và file JSON (mẫu Repository)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, List

from maintenance.application.interfaces import IRepository, T
from maintenance.domain.exceptions import (
    DuplicateError,
    MaintenanceError,
    NotFoundError,
    StorageError,
)


class InMemoryRepository(IRepository[T]):
    """Lưu trong bộ nhớ (dùng cho kiểm thử, hoặc làm lớp cha của kho lưu file)."""

    def __init__(self) -> None:
        self._items: Dict[str, T] = {}

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise DuplicateError(f"Mã '{entity.id}' đã tồn tại")
        self._items[entity.id] = entity
        self._persist()

    def get(self, entity_id: str) -> T:
        try:
            return self._items[entity_id]
        except KeyError as exc:
            raise NotFoundError(f"Không tìm thấy đối tượng có mã '{entity_id}'") from exc

    def get_all(self) -> List[T]:
        return list(self._items.values())

    def update(self, entity: T) -> None:
        if entity.id not in self._items:
            raise NotFoundError(f"Không tìm thấy đối tượng có mã '{entity.id}'")
        self._items[entity.id] = entity
        self._persist()

    def remove(self, entity_id: str) -> None:
        if entity_id not in self._items:
            raise NotFoundError(f"Không tìm thấy đối tượng có mã '{entity_id}'")
        del self._items[entity_id]
        self._persist()

    def exists(self, entity_id: str) -> bool:
        return entity_id in self._items

    def _persist(self) -> None:
        """Móc để lớp con ghi dữ liệu ra nơi lưu trữ; mặc định không làm gì."""


class JsonRepository(InMemoryRepository[T]):
    """Lưu mỗi loại thực thể trong một file JSON; ghi nguyên tử để tránh hỏng file."""

    def __init__(self, file_path: Path, from_dict: Callable[[Dict[str, Any]], T]) -> None:
        super().__init__()
        self._path = Path(file_path)
        self._from_dict = from_dict
        self._load()

    @property
    def file_path(self) -> Path:
        return self._path

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(f"Không đọc được file dữ liệu {self._path}: {exc}") from exc
        if not isinstance(raw, list):
            raise StorageError(f"File dữ liệu {self._path} phải chứa một danh sách")
        for record in raw:
            try:
                entity = self._from_dict(record)
            except (KeyError, TypeError, ValueError, MaintenanceError) as exc:
                raise StorageError(f"Bản ghi lỗi trong {self._path}: {exc}") from exc
            self._items[entity.id] = entity

    def _persist(self) -> None:
        temp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp_path, "w", encoding="utf-8") as handle:
                json.dump([e.to_dict() for e in self._items.values()], handle, ensure_ascii=False, indent=2)
            os.replace(temp_path, self._path)
        except OSError as exc:
            raise StorageError(f"Không ghi được file dữ liệu {self._path}: {exc}") from exc
