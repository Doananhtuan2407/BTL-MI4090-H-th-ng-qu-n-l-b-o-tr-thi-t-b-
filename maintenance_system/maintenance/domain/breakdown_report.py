"""Báo cáo sự cố hỏng hóc."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from .base import Entity
from .enums import Severity
from .exceptions import BusinessRuleError
from .validators import parse_enum, parse_iso_date, require_date, require_text


class BreakdownReport(Entity):
    """Ghi nhận một sự cố của thiết bị; là đầu vào để sinh phiếu sửa chữa."""

    def __init__(
        self,
        report_id: str,
        asset_id: str,
        reported_date: date,
        description: str,
        severity: Severity = Severity.MEDIUM,
        handled: bool = False,
        work_order_id: Optional[str] = None,
    ) -> None:
        super().__init__(report_id)
        self._asset_id = require_text(asset_id, "Mã thiết bị")
        self._reported_date = require_date(reported_date, "Ngày báo sự cố")
        self._description = require_text(description, "Mô tả sự cố")
        self._severity = parse_enum(Severity, severity, "Mức độ nghiêm trọng")
        self._handled = bool(handled)
        self._work_order_id = work_order_id

    @property
    def asset_id(self) -> str:
        return self._asset_id

    @property
    def reported_date(self) -> date:
        return self._reported_date

    @property
    def description(self) -> str:
        return self._description

    @property
    def severity(self) -> Severity:
        return self._severity

    @property
    def handled(self) -> bool:
        return self._handled

    @property
    def work_order_id(self) -> Optional[str]:
        return self._work_order_id

    def mark_handled(self, work_order_id: str) -> None:
        """Gắn báo cáo với phiếu công việc đã xử lý nó."""
        if self._handled:
            raise BusinessRuleError(f"Báo cáo {self.id} đã được xử lý")
        self._work_order_id = require_text(work_order_id, "Mã phiếu")
        self._handled = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.id,
            "asset_id": self._asset_id,
            "reported_date": self._reported_date.isoformat(),
            "description": self._description,
            "severity": self._severity.value,
            "handled": self._handled,
            "work_order_id": self._work_order_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BreakdownReport":
        return cls(
            data["report_id"],
            data["asset_id"],
            parse_iso_date(data["reported_date"], "Ngày báo sự cố"),
            data["description"],
            data.get("severity", Severity.MEDIUM.value),
            data.get("handled", False),
            data.get("work_order_id"),
        )
