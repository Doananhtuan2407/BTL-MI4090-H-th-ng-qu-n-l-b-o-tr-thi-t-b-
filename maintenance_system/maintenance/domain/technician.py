"""Kỹ thuật viên."""
from __future__ import annotations

from typing import Any, Dict

from .base import Entity
from .exceptions import BusinessRuleError
from .validators import require_non_negative, require_positive_int, require_text


class Technician(Entity):
    """Kỹ thuật viên thực hiện phiếu công việc."""

    def __init__(
        self,
        technician_id: str,
        name: str,
        specialty: str,
        max_active_orders: int = 3,
        active_order_count: int = 0,
    ) -> None:
        super().__init__(technician_id)
        self._name = require_text(name, "Tên kỹ thuật viên")
        self._specialty = require_text(specialty, "Chuyên môn").lower()
        self._max_active_orders = require_positive_int(max_active_orders, "Số phiếu tối đa")
        self._active_order_count = int(require_non_negative(active_order_count, "Số phiếu đang xử lý"))

    @property
    def name(self) -> str:
        return self._name

    @property
    def specialty(self) -> str:
        return self._specialty

    @property
    def max_active_orders(self) -> int:
        return self._max_active_orders

    @property
    def active_order_count(self) -> int:
        return self._active_order_count

    def matches(self, category: str) -> bool:
        """Chuyên môn có khớp nhóm thiết bị không."""
        return self._specialty == category.strip().lower()

    def can_take_order(self) -> bool:
        """Quy tắc R3: chỉ nhận thêm phiếu khi chưa đạt giới hạn đồng thời."""
        return self._active_order_count < self._max_active_orders

    def take_order(self) -> None:
        """Nhận thêm một phiếu."""
        if not self.can_take_order():
            raise BusinessRuleError(
                f"Kỹ thuật viên {self._name} đã đủ {self._max_active_orders} phiếu đang xử lý"
            )
        self._active_order_count += 1

    def release_order(self) -> None:
        """Hoàn thành/hủy một phiếu."""
        if self._active_order_count > 0:
            self._active_order_count -= 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "technician_id": self.id,
            "name": self._name,
            "specialty": self._specialty,
            "max_active_orders": self._max_active_orders,
            "active_order_count": self._active_order_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Technician":
        return cls(
            data["technician_id"],
            data["name"],
            data["specialty"],
            data.get("max_active_orders", 3),
            data.get("active_order_count", 0),
        )
