"""Lớp cơ sở cho mọi thực thể trong miền nghiệp vụ."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from .exceptions import ValidationError


class Entity(ABC):
    """Thực thể có mã định danh duy nhất, không đổi sau khi tạo."""

    def __init__(self, entity_id: str) -> None:
        if not isinstance(entity_id, str) or not entity_id.strip():
            raise ValidationError("Mã định danh không được để trống")
        self._id = entity_id.strip()

    @property
    def id(self) -> str:
        return self._id

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Chuyển thực thể thành dict để lưu trữ."""

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self._id == other._id  # type: ignore[attr-defined]

    def __hash__(self) -> int:
        return hash((type(self).__name__, self._id))

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self._id}>"
