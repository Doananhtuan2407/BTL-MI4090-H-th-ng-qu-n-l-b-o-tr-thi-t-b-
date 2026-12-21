"""Vật tư, phụ tùng và bản ghi sử dụng vật tư."""
from __future__ import annotations

from typing import Any, Dict

from .base import Entity
from .exceptions import InsufficientStockError
from .validators import (
    require_non_negative,
    require_positive_int,
    require_text,
)


class SparePart(Entity):
    """Vật tư / phụ tùng trong kho."""

    def __init__(
        self,
        part_id: str,
        name: str,
        stock_qty: int,
        unit_price: float,
        min_stock: int = 0,
    ) -> None:
        super().__init__(part_id)
        self._name = require_text(name, "Tên vật tư")
        self._stock_qty = int(require_non_negative(stock_qty, "Số lượng tồn"))
        self._unit_price = require_non_negative(unit_price, "Đơn giá")
        self._min_stock = int(require_non_negative(min_stock, "Ngưỡng tồn tối thiểu"))

    @property
    def name(self) -> str:
        return self._name

    @property
    def stock_qty(self) -> int:
        return self._stock_qty

    @property
    def unit_price(self) -> float:
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value: float) -> None:
        self._unit_price = require_non_negative(value, "Đơn giá")

    @property
    def min_stock(self) -> int:
        return self._min_stock

    def is_low_stock(self) -> bool:
        """Tồn kho đã chạm hoặc dưới ngưỡng tối thiểu."""
        return self._stock_qty <= self._min_stock

    def issue(self, quantity: int) -> None:
        """Quy tắc R2: xuất kho không được vượt quá số lượng tồn."""
        quantity = require_positive_int(quantity, "Số lượng xuất")
        if quantity > self._stock_qty:
            raise InsufficientStockError(
                f"Không đủ tồn kho '{self._name}': còn {self._stock_qty}, cần {quantity}"
            )
        self._stock_qty -= quantity

    def restock(self, quantity: int) -> None:
        """Nhập thêm vật tư vào kho."""
        self._stock_qty += require_positive_int(quantity, "Số lượng nhập")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "part_id": self.id,
            "name": self._name,
            "stock_qty": self._stock_qty,
            "unit_price": self._unit_price,
            "min_stock": self._min_stock,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SparePart":
        return cls(
            data["part_id"],
            data["name"],
            data["stock_qty"],
            data["unit_price"],
            data.get("min_stock", 0),
        )


class SparePartUsage:
    """Một dòng vật tư đã dùng trong phiếu (thuộc về đúng một phiếu - quan hệ hợp thành)."""

    def __init__(self, part_id: str, quantity: int, unit_price_at_use: float) -> None:
        self._part_id = require_text(part_id, "Mã vật tư")
        self._quantity = require_positive_int(quantity, "Số lượng vật tư")
        self._unit_price_at_use = require_non_negative(unit_price_at_use, "Đơn giá lúc dùng")

    @property
    def part_id(self) -> str:
        return self._part_id

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def unit_price_at_use(self) -> float:
        return self._unit_price_at_use

    @property
    def cost(self) -> float:
        """Thành tiền của dòng vật tư."""
        return self._quantity * self._unit_price_at_use

    def to_dict(self) -> Dict[str, Any]:
        return {
            "part_id": self._part_id,
            "quantity": self._quantity,
            "unit_price_at_use": self._unit_price_at_use,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SparePartUsage":
        return cls(data["part_id"], data["quantity"], data["unit_price_at_use"])
