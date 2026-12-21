"""Dịch vụ ghi nhận sự cố (Use Case 3)."""
from __future__ import annotations

from datetime import date
from typing import Callable, List, Tuple

from maintenance.application.events import EventBus
from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IRepository
from maintenance.application.services.work_order_service import WorkOrderService
from maintenance.domain.breakdown_report import BreakdownReport
from maintenance.domain.enums import AssetStatus, OrderType, Severity
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.events import DomainEvent, EventName
from maintenance.domain.exceptions import BusinessRuleError
from maintenance.domain.work_order import WorkOrder


class BreakdownService:
    """Ghi nhận sự cố, đánh dấu thiết bị hỏng và sinh phiếu sửa chữa."""

    def __init__(
        self,
        report_repo: IRepository[BreakdownReport],
        asset_repo: IRepository[EquipmentAsset],
        work_order_service: WorkOrderService,
        event_bus: EventBus,
        clock: Callable[[], date] = date.today,
    ) -> None:
        self._reports = report_repo
        self._assets = asset_repo
        self._orders = work_order_service
        self._events = event_bus
        self._clock = clock

    def report_breakdown(
        self, asset_id: str, description: str, severity: Severity = Severity.MEDIUM
    ) -> Tuple[BreakdownReport, WorkOrder]:
        """Tạo báo cáo sự cố và phiếu sửa chữa tương ứng."""
        asset = self._assets.get(asset_id)
        if asset.status is AssetStatus.RETIRED:
            raise BusinessRuleError(f"Thiết bị {asset_id} đã thanh lý")
        report_id = generate_id("BR", [r.id for r in self._reports.get_all()])
        # Tạo phiếu trước: nếu vi phạm quy tắc (đã có phiếu mở...) thì chưa ghi gì cả.
        order = self._orders.create_order(
            asset_id, OrderType.CORRECTIVE, description, source_report_id=report_id
        )
        report = BreakdownReport(
            report_id, asset_id, self._clock(), description, severity,
            handled=True, work_order_id=order.id,
        )
        self._reports.add(report)
        if asset.status is AssetStatus.ACTIVE:
            asset.change_status(AssetStatus.BROKEN)
            self._assets.update(asset)
        self._events.publish(DomainEvent(
            EventName.ASSET_BROKEN,
            f"Thiết bị {asset.name} gặp sự cố ({report.severity.value}), phiếu sửa chữa {order.id}",
            {"asset_id": asset_id, "order_id": order.id},
        ))
        return report, order

    def list_reports(self) -> List[BreakdownReport]:
        return self._reports.get_all()
