"""Dịch vụ quản lý vật tư phụ tùng (Use Case 5)."""
from __future__ import annotations

from typing import List, Optional

from maintenance.application.events import EventBus
from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IRepository
from maintenance.domain.events import DomainEvent, EventName
from maintenance.domain.spare_part import SparePart, SparePartUsage


class InventoryService:
    """Thêm, nhập kho, xuất kho vật tư và cảnh báo tồn thấp."""

    def __init__(self, part_repo: IRepository[SparePart], event_bus: EventBus, default_min_stock: int = 5) -> None:
        self._parts = part_repo
        self._events = event_bus
        self._default_min_stock = default_min_stock

    def add_part(self, name: str, stock_qty: int, unit_price: float, min_stock: Optional[int] = None) -> SparePart:
        part = SparePart(
            generate_id("PART", [p.id for p in self._parts.get_all()]),
            name,
            stock_qty,
            unit_price,
            self._default_min_stock if min_stock is None else min_stock,
        )
        self._parts.add(part)
        return part

    def restock(self, part_id: str, quantity: int) -> SparePart:
        """Nhập thêm vật tư."""
        part = self._parts.get(part_id)
        part.restock(quantity)
        self._parts.update(part)
        return part

    def issue_part(self, part_id: str, quantity: int) -> SparePartUsage:
        """Xuất kho cho phiếu công việc; trả về dòng sử dụng ghi nhận đơn giá lúc xuất."""
        part = self._parts.get(part_id)
        unit_price = part.unit_price
        part.issue(quantity)  # quy tắc R2 nằm trong SparePart.issue
        self._parts.update(part)
        if part.is_low_stock():
            self._events.publish(DomainEvent(
                EventName.LOW_STOCK,
                f"Cảnh báo: vật tư '{part.name}' còn {part.stock_qty} (ngưỡng {part.min_stock})",
                {"part_id": part.id},
            ))
        return SparePartUsage(part.id, quantity, unit_price)

    def get_part(self, part_id: str) -> SparePart:
        return self._parts.get(part_id)

    def list_parts(self) -> List[SparePart]:
        return self._parts.get_all()

    def list_low_stock(self) -> List[SparePart]:
        return [p for p in self._parts.get_all() if p.is_low_stock()]
