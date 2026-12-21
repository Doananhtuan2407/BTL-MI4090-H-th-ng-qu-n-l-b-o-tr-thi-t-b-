"""Các kiểu liệt kê dùng trong miền nghiệp vụ."""
from __future__ import annotations

from enum import Enum


class AssetStatus(str, Enum):
    """Trạng thái của thiết bị."""

    ACTIVE = "ACTIVE"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE"
    BROKEN = "BROKEN"
    RETIRED = "RETIRED"


class OrderType(str, Enum):
    """Loại phiếu công việc."""

    PREVENTIVE = "PREVENTIVE"
    CORRECTIVE = "CORRECTIVE"


class OrderStatus(str, Enum):
    """Trạng thái của phiếu công việc."""

    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Severity(str, Enum):
    """Mức độ nghiêm trọng của sự cố."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
