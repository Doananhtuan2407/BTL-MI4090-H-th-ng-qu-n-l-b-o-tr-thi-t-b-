"""Bộ phận / khu vực sử dụng thiết bị."""
from __future__ import annotations

from typing import Any, Dict

from .base import Entity
from .validators import require_text


class Department(Entity):
    """Bộ phận (xưởng, phòng, đội...) đang quản lý thiết bị."""

    def __init__(self, department_id: str, name: str, location: str = "") -> None:
        super().__init__(department_id)
        self._name = require_text(name, "Tên bộ phận")
        self._location = str(location).strip()

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = require_text(value, "Tên bộ phận")

    @property
    def location(self) -> str:
        return self._location

    @location.setter
    def location(self, value: str) -> None:
        self._location = str(value).strip()

    def to_dict(self) -> Dict[str, Any]:
        return {"department_id": self.id, "name": self._name, "location": self._location}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Department":
        return cls(data["department_id"], data["name"], data.get("location", ""))
