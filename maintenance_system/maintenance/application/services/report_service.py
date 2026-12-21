"""Dịch vụ thống kê báo cáo (Use Case 6)."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List

from maintenance.application.interfaces import IRepository
from maintenance.domain.breakdown_report import BreakdownReport
from maintenance.domain.enums import OrderStatus
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.work_order import WorkOrder


@dataclass(frozen=True)
class AssetCostRow:
    """Một dòng thống kê chi phí bảo trì của thiết bị."""

    asset_id: str
    asset_name: str
    order_count: int
    total_cost: float


@dataclass(frozen=True)
class BreakdownCountRow:
    """Số lần hỏng của thiết bị."""

    asset_id: str
    asset_name: str
    breakdown_count: int


class ReportService:
    """Chỉ đọc dữ liệu để tổng hợp thống kê."""

    def __init__(
        self,
        order_repo: IRepository[WorkOrder],
        asset_repo: IRepository[EquipmentAsset],
        report_repo: IRepository[BreakdownReport],
    ) -> None:
        self._orders = order_repo
        self._assets = asset_repo
        self._reports = report_repo

    def completed_cost_by_asset(self) -> List[AssetCostRow]:
        """Chi phí các phiếu đã hoàn thành, gom theo thiết bị, giảm dần."""
        totals: Dict[str, List[float]] = {}
        for order in self._orders.get_all():
            if order.status is OrderStatus.COMPLETED:
                entry = totals.setdefault(order.asset_id, [0, 0.0])
                entry[0] += 1
                entry[1] += order.total_cost()
        rows = [
            AssetCostRow(aid, self._assets.get(aid).name, int(count), cost)
            for aid, (count, cost) in totals.items()
        ]
        return sorted(rows, key=lambda r: r.total_cost, reverse=True)

    def history_of_asset(self, asset_id: str) -> List[WorkOrder]:
        """Lịch sử phiếu của một thiết bị, mới nhất trước."""
        self._assets.get(asset_id)
        orders = [o for o in self._orders.get_all() if o.asset_id == asset_id]
        return sorted(orders, key=lambda o: (o.created_date, o.id), reverse=True)

    def order_status_summary(self) -> Dict[OrderStatus, int]:
        """Số phiếu theo từng trạng thái."""
        counter = Counter(o.status for o in self._orders.get_all())
        return {status: counter.get(status, 0) for status in OrderStatus}

    def total_maintenance_cost(self) -> float:
        return sum(o.total_cost() for o in self._orders.get_all() if o.status is OrderStatus.COMPLETED)

    def top_breakdown_assets(self, limit: int = 5) -> List[BreakdownCountRow]:
        """Các thiết bị hỏng nhiều lần nhất."""
        counter = Counter(r.asset_id for r in self._reports.get_all())
        rows = [
            BreakdownCountRow(aid, self._assets.get(aid).name, count)
            for aid, count in counter.most_common(limit)
        ]
        return rows
