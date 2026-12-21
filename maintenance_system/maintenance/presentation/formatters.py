"""Định dạng và nhãn tiếng Việt để hiển thị."""
from __future__ import annotations

from datetime import date
from typing import Dict, Optional

from maintenance.domain.enums import AssetStatus, OrderStatus, OrderType, Severity

ASSET_STATUS_LABELS: Dict[AssetStatus, str] = {
    AssetStatus.ACTIVE: "Đang hoạt động",
    AssetStatus.UNDER_MAINTENANCE: "Đang bảo trì",
    AssetStatus.BROKEN: "Hỏng",
    AssetStatus.RETIRED: "Đã thanh lý",
}

ORDER_STATUS_LABELS: Dict[OrderStatus, str] = {
    OrderStatus.OPEN: "Mới tạo",
    OrderStatus.ASSIGNED: "Đã phân công",
    OrderStatus.IN_PROGRESS: "Đang xử lý",
    OrderStatus.COMPLETED: "Hoàn thành",
    OrderStatus.CANCELLED: "Đã hủy",
}

ORDER_TYPE_LABELS: Dict[OrderType, str] = {
    OrderType.PREVENTIVE: "Định kỳ",
    OrderType.CORRECTIVE: "Sự cố",
}

SEVERITY_LABELS: Dict[Severity, str] = {
    Severity.LOW: "Thấp",
    Severity.MEDIUM: "Trung bình",
    Severity.HIGH: "Cao",
    Severity.CRITICAL: "Nghiêm trọng",
}


def format_money(value: float) -> str:
    """1500000 -> '1.500.000 đ'."""
    return f"{value:,.0f}".replace(",", ".") + " đ"


def format_date(value: Optional[date]) -> str:
    """Ngày dạng dd/mm/yyyy, '-' nếu không có."""
    return value.strftime("%d/%m/%Y") if value else "-"
