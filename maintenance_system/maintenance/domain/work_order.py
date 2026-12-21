"""Phiếu công việc bảo trì / sửa chữa."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from .base import Entity
from .enums import OrderStatus, OrderType
from .exceptions import BusinessRuleError
from .spare_part import SparePartUsage
from .validators import (
    iso_or_none,
    optional_date,
    parse_enum,
    parse_iso_date,
    parse_optional_iso_date,
    require_date,
    require_non_negative,
    require_text,
)

_CLOSED_STATUSES = (OrderStatus.COMPLETED, OrderStatus.CANCELLED)


class WorkOrder(Entity):
    """Phiếu công việc: vòng đời OPEN -> ASSIGNED -> IN_PROGRESS -> COMPLETED (hoặc CANCELLED)."""

    def __init__(
        self,
        order_id: str,
        asset_id: str,
        order_type: OrderType,
        created_date: date,
        description: str = "",
        status: OrderStatus = OrderStatus.OPEN,
        technician_id: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        labor_cost: float = 0.0,
        usages: Optional[List[SparePartUsage]] = None,
        source_report_id: Optional[str] = None,
        schedule_id: Optional[str] = None,
    ) -> None:
        super().__init__(order_id)
        self._asset_id = require_text(asset_id, "Mã thiết bị")
        self._order_type = parse_enum(OrderType, order_type, "Loại phiếu")
        self._created_date = require_date(created_date, "Ngày tạo phiếu")
        self._description = str(description).strip()
        self._status = parse_enum(OrderStatus, status, "Trạng thái phiếu")
        self._technician_id = technician_id
        self._start_date = optional_date(start_date, "Ngày bắt đầu")
        self._end_date = optional_date(end_date, "Ngày hoàn thành")
        self._labor_cost = require_non_negative(labor_cost, "Chi phí nhân công")
        self._usages: List[SparePartUsage] = list(usages or [])
        self._source_report_id = source_report_id
        self._schedule_id = schedule_id

    # ---- truy cập -------------------------------------------------------------
    @property
    def asset_id(self) -> str:
        return self._asset_id

    @property
    def order_type(self) -> OrderType:
        return self._order_type

    @property
    def created_date(self) -> date:
        return self._created_date

    @property
    def description(self) -> str:
        return self._description

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def technician_id(self) -> Optional[str]:
        return self._technician_id

    @property
    def start_date(self) -> Optional[date]:
        return self._start_date

    @property
    def end_date(self) -> Optional[date]:
        return self._end_date

    @property
    def labor_cost(self) -> float:
        return self._labor_cost

    @property
    def usages(self) -> Tuple[SparePartUsage, ...]:
        return tuple(self._usages)

    @property
    def source_report_id(self) -> Optional[str]:
        return self._source_report_id

    @property
    def schedule_id(self) -> Optional[str]:
        return self._schedule_id

    @property
    def is_open(self) -> bool:
        """Phiếu còn đang mở (chưa hoàn thành/hủy)."""
        return self._status not in _CLOSED_STATUSES

    # ---- quy tắc R4: phiếu đã đóng thì không được sửa -------------------------
    def _ensure_editable(self) -> None:
        if self._status in _CLOSED_STATUSES:
            raise BusinessRuleError(
                f"Phiếu {self.id} đã đóng ({self._status.value}), không được chỉnh sửa"
            )

    # ---- vòng đời -------------------------------------------------------------
    def assign(self, technician_id: str) -> None:
        """OPEN -> ASSIGNED."""
        self._ensure_editable()
        if self._status is not OrderStatus.OPEN:
            raise BusinessRuleError("Chỉ phiếu ở trạng thái OPEN mới được phân công")
        self._technician_id = require_text(technician_id, "Mã kỹ thuật viên")
        self._status = OrderStatus.ASSIGNED

    def start(self, start_date: date) -> None:
        """ASSIGNED -> IN_PROGRESS."""
        self._ensure_editable()
        if self._status is not OrderStatus.ASSIGNED:
            raise BusinessRuleError("Chỉ phiếu đã phân công (ASSIGNED) mới được bắt đầu xử lý")
        self._start_date = require_date(start_date, "Ngày bắt đầu")
        self._status = OrderStatus.IN_PROGRESS

    def ensure_can_use_parts(self) -> None:
        """Kiểm tra phiếu có được phép dùng vật tư (gọi trước khi trừ kho)."""
        self._ensure_editable()
        if self._status is not OrderStatus.IN_PROGRESS:
            raise BusinessRuleError("Chỉ phiếu đang xử lý (IN_PROGRESS) mới được sử dụng vật tư")

    def add_part_usage(self, usage: SparePartUsage) -> None:
        """Thêm một dòng vật tư đã dùng."""
        self.ensure_can_use_parts()
        self._usages.append(usage)

    def complete(self, end_date: date, labor_cost: float) -> None:
        """IN_PROGRESS -> COMPLETED."""
        self._ensure_editable()
        if self._status is not OrderStatus.IN_PROGRESS:
            raise BusinessRuleError("Chỉ phiếu đang xử lý (IN_PROGRESS) mới được hoàn thành")
        end_date = require_date(end_date, "Ngày hoàn thành")
        if self._start_date is not None and end_date < self._start_date:
            raise BusinessRuleError("Ngày hoàn thành không được trước ngày bắt đầu")
        self._labor_cost = require_non_negative(labor_cost, "Chi phí nhân công")
        self._end_date = end_date
        self._status = OrderStatus.COMPLETED

    def cancel(self) -> None:
        """OPEN/ASSIGNED -> CANCELLED."""
        self._ensure_editable()
        if self._status not in (OrderStatus.OPEN, OrderStatus.ASSIGNED):
            raise BusinessRuleError("Chỉ được hủy phiếu chưa bắt đầu xử lý")
        self._status = OrderStatus.CANCELLED

    def total_cost(self) -> float:
        """Quy tắc R5: tổng chi phí = nhân công + vật tư."""
        return self._labor_cost + sum(u.cost for u in self._usages)

    # ---- lưu trữ --------------------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.id,
            "asset_id": self._asset_id,
            "order_type": self._order_type.value,
            "created_date": self._created_date.isoformat(),
            "description": self._description,
            "status": self._status.value,
            "technician_id": self._technician_id,
            "start_date": iso_or_none(self._start_date),
            "end_date": iso_or_none(self._end_date),
            "labor_cost": self._labor_cost,
            "usages": [u.to_dict() for u in self._usages],
            "source_report_id": self._source_report_id,
            "schedule_id": self._schedule_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkOrder":
        return cls(
            order_id=data["order_id"],
            asset_id=data["asset_id"],
            order_type=data["order_type"],
            created_date=parse_iso_date(data["created_date"], "Ngày tạo phiếu"),
            description=data.get("description", ""),
            status=data.get("status", OrderStatus.OPEN.value),
            technician_id=data.get("technician_id"),
            start_date=parse_optional_iso_date(data.get("start_date"), "Ngày bắt đầu"),
            end_date=parse_optional_iso_date(data.get("end_date"), "Ngày hoàn thành"),
            labor_cost=data.get("labor_cost", 0.0),
            usages=[SparePartUsage.from_dict(u) for u in data.get("usages", [])],
            source_report_id=data.get("source_report_id"),
            schedule_id=data.get("schedule_id"),
        )
