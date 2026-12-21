"""Sự kiện miền nghiệp vụ (dùng cho mẫu Observer)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict


class EventName:
    """Tên các sự kiện hệ thống phát ra."""

    ORDER_CREATED = "ORDER_CREATED"
    ORDER_ASSIGNED = "ORDER_ASSIGNED"
    ORDER_COMPLETED = "ORDER_COMPLETED"
    ASSET_BROKEN = "ASSET_BROKEN"
    LOW_STOCK = "LOW_STOCK"


@dataclass(frozen=True)
class DomainEvent:
    """Một sự kiện đã xảy ra trong hệ thống."""

    name: str
    message: str
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
