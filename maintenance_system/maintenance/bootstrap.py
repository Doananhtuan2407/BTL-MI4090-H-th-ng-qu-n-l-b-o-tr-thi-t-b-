"""Gốc lắp ráp (composition root): tạo các đối tượng và nối chúng lại với nhau.

Đây là nơi duy nhất biết cả bốn tầng; các tầng còn lại chỉ phụ thuộc vào interface.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from maintenance.application.events import EventBus, LoggingListener, NotificationCollector
from maintenance.application.factory import EquipmentFactory
from maintenance.application.hub import ServiceHub
from maintenance.application.interfaces import IRepository
from maintenance.application.services.asset_service import AssetService
from maintenance.application.services.breakdown_service import BreakdownService
from maintenance.application.services.catalog_service import CatalogService
from maintenance.application.services.inventory_service import InventoryService
from maintenance.application.services.report_service import ReportService
from maintenance.application.services.schedule_service import ScheduleService
from maintenance.application.services.work_order_service import WorkOrderService
from maintenance.application.strategies import create_strategy
from maintenance.domain.breakdown_report import BreakdownReport
from maintenance.domain.department import Department
from maintenance.domain.schedule import MaintenanceSchedule
from maintenance.domain.spare_part import SparePart
from maintenance.domain.technician import Technician
from maintenance.domain.work_order import WorkOrder
from maintenance.infrastructure.config import AppConfig
from maintenance.infrastructure.repositories import InMemoryRepository, JsonRepository

RepositoryFactory = Callable[[str, Callable[[Dict[str, Any]], Any]], IRepository]


def json_repository_factory(data_dir: Path) -> RepositoryFactory:
    """Kho lưu file JSON trong data_dir."""

    def create(name: str, from_dict: Callable[[Dict[str, Any]], Any]) -> IRepository:
        return JsonRepository(Path(data_dir) / f"{name}.json", from_dict)

    return create


def memory_repository_factory(name: str, from_dict: Callable[[Dict[str, Any]], Any]) -> IRepository:
    """Kho lưu trong bộ nhớ (kiểm thử)."""
    return InMemoryRepository()


def build_hub(
    config: AppConfig,
    repository_factory: Optional[RepositoryFactory] = None,
    clock: Callable[[], date] = date.today,
) -> ServiceHub:
    """Lắp ráp toàn bộ dịch vụ theo cấu hình."""
    make_repo = repository_factory or json_repository_factory(config.data_dir)
    factory = EquipmentFactory()

    departments = make_repo("departments", Department.from_dict)
    assets = make_repo("assets", factory.from_dict)
    schedules = make_repo("schedules", MaintenanceSchedule.from_dict)
    reports = make_repo("reports", BreakdownReport.from_dict)
    orders = make_repo("orders", WorkOrder.from_dict)
    technicians = make_repo("technicians", Technician.from_dict)
    parts = make_repo("parts", SparePart.from_dict)

    notifications = NotificationCollector()
    bus = EventBus()
    bus.subscribe(LoggingListener())
    bus.subscribe(notifications)

    inventory = InventoryService(parts, bus, config.default_min_stock)
    order_service = WorkOrderService(
        orders, assets, technicians, schedules, inventory,
        create_strategy(config.assignment_strategy), bus, clock,
    )
    return ServiceHub(
        assets=AssetService(assets, departments, orders, schedules, factory),
        schedules=ScheduleService(schedules, assets, order_service, clock),
        orders=order_service,
        breakdowns=BreakdownService(reports, assets, order_service, bus, clock),
        inventory=inventory,
        catalog=CatalogService(departments, technicians, config.max_active_orders),
        reports=ReportService(orders, assets, reports),
        notifications=notifications,
    )
