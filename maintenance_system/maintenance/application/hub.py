"""Tập hợp các dịch vụ để tầng giao diện sử dụng."""
from __future__ import annotations

from dataclasses import dataclass

from maintenance.application.events import NotificationCollector
from maintenance.application.services.asset_service import AssetService
from maintenance.application.services.breakdown_service import BreakdownService
from maintenance.application.services.catalog_service import CatalogService
from maintenance.application.services.inventory_service import InventoryService
from maintenance.application.services.report_service import ReportService
from maintenance.application.services.schedule_service import ScheduleService
from maintenance.application.services.work_order_service import WorkOrderService


@dataclass
class ServiceHub:
    """Điểm truy cập duy nhất mà giao diện cần để gọi nghiệp vụ."""

    assets: AssetService
    schedules: ScheduleService
    orders: WorkOrderService
    breakdowns: BreakdownService
    inventory: InventoryService
    catalog: CatalogService
    reports: ReportService
    notifications: NotificationCollector
