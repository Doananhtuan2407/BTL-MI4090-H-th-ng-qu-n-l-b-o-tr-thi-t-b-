"""Lịch bảo trì định kỳ."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict

from .base import Entity
from .exceptions import BusinessRuleError
from .validators import parse_iso_date, require_date, require_positive_int, require_text


class MaintenanceSchedule(Entity):
    """Lịch bảo trì định kỳ của một thiết bị."""

    def __init__(self, schedule_id: str, asset_id: str, interval_days: int, last_done_date: date) -> None:
        super().__init__(schedule_id)
        self._asset_id = require_text(asset_id, "Mã thiết bị")
        self._interval_days = require_positive_int(interval_days, "Chu kỳ bảo trì (ngày)")
        self._last_done_date = require_date(last_done_date, "Ngày bảo trì gần nhất")

    @property
    def asset_id(self) -> str:
        return self._asset_id

    @property
    def interval_days(self) -> int:
        return self._interval_days

    @interval_days.setter
    def interval_days(self, value: int) -> None:
        self._interval_days = require_positive_int(value, "Chu kỳ bảo trì (ngày)")

    @property
    def last_done_date(self) -> date:
        return self._last_done_date

    @property
    def next_due_date(self) -> date:
        return self.calc_next_due_date()

    def calc_next_due_date(self) -> date:
        """Quy tắc R1: ngày đến hạn kế tiếp = ngày bảo trì gần nhất + chu kỳ."""
        return self._last_done_date + timedelta(days=self._interval_days)

    def is_due(self, today: date) -> bool:
        """Đã đến (hoặc quá) hạn bảo trì hay chưa."""
        return today >= self.calc_next_due_date()

    def days_until_due(self, today: date) -> int:
        """Số ngày còn lại đến hạn (âm nếu đã quá hạn)."""
        return (self.calc_next_due_date() - today).days

    def mark_done(self, done_date: date) -> None:
        """Ghi nhận đã bảo trì xong vào ngày done_date."""
        done_date = require_date(done_date, "Ngày bảo trì")
        if done_date < self._last_done_date:
            raise BusinessRuleError("Ngày bảo trì mới không được trước ngày bảo trì gần nhất")
        self._last_done_date = done_date

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schedule_id": self.id,
            "asset_id": self._asset_id,
            "interval_days": self._interval_days,
            "last_done_date": self._last_done_date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MaintenanceSchedule":
        return cls(
            data["schedule_id"],
            data["asset_id"],
            data["interval_days"],
            parse_iso_date(data["last_done_date"], "Ngày bảo trì gần nhất"),
        )
