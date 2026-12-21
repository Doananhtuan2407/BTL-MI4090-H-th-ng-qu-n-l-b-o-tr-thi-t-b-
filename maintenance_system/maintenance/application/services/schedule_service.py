"""Dịch vụ lịch bảo trì định kỳ (Use Case 2)."""
from __future__ import annotations

from datetime import date
from typing import Callable, List, Optional

from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IRepository
from maintenance.application.services.work_order_service import WorkOrderService
from maintenance.domain.enums import AssetStatus, OrderType
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.exceptions import DuplicateError
from maintenance.domain.schedule import MaintenanceSchedule
from maintenance.domain.work_order import WorkOrder


class ScheduleService:
    """Lập lịch, kiểm tra đến hạn và sinh phiếu bảo trì định kỳ."""

    def __init__(
        self,
        schedule_repo: IRepository[MaintenanceSchedule],
        asset_repo: IRepository[EquipmentAsset],
        work_order_service: WorkOrderService,
        clock: Callable[[], date] = date.today,
    ) -> None:
        self._schedules = schedule_repo
        self._assets = asset_repo
        self._orders = work_order_service
        self._clock = clock

    def create_schedule(
        self,
        asset_id: str,
        interval_days: Optional[int] = None,
        last_done_date: Optional[date] = None,
    ) -> MaintenanceSchedule:
        """Tạo lịch cho thiết bị; chu kỳ mặc định lấy theo loại thiết bị (đa hình)."""
        asset = self._assets.get(asset_id)
        if self.find_by_asset(asset_id) is not None:
            raise DuplicateError(f"Thiết bị {asset_id} đã có lịch bảo trì")
        schedule = MaintenanceSchedule(
            generate_id("SCH", [s.id for s in self._schedules.get_all()]),
            asset_id,
            interval_days if interval_days is not None else asset.get_maintenance_interval_days(),
            last_done_date or asset.purchase_date,
        )
        self._schedules.add(schedule)
        return schedule

    def update_interval(self, schedule_id: str, interval_days: int) -> MaintenanceSchedule:
        schedule = self._schedules.get(schedule_id)
        schedule.interval_days = interval_days
        self._schedules.update(schedule)
        return schedule

    def current_date(self) -> date:
        """Ngày hiện tại theo đồng hồ của hệ thống (có thể thay thế khi kiểm thử)."""
        return self._clock()

    def find_by_asset(self, asset_id: str) -> Optional[MaintenanceSchedule]:
        for schedule in self._schedules.get_all():
            if schedule.asset_id == asset_id:
                return schedule
        return None

    def list_schedules(self) -> List[MaintenanceSchedule]:
        return self._schedules.get_all()

    def list_due(self, today: Optional[date] = None) -> List[MaintenanceSchedule]:
        """Các lịch đã đến hạn, sắp theo ngày đến hạn."""
        current = today or self._clock()
        due = [s for s in self._schedules.get_all() if s.is_due(current)]
        return sorted(due, key=lambda s: s.next_due_date)

    def generate_preventive_orders(self, today: Optional[date] = None) -> List[WorkOrder]:
        """Sinh phiếu bảo trì định kỳ cho thiết bị đến hạn (bỏ qua thiết bị đã thanh lý hoặc đã có phiếu mở)."""
        created: List[WorkOrder] = []
        for schedule in self.list_due(today):
            asset = self._assets.get(schedule.asset_id)
            if asset.status is AssetStatus.RETIRED or self._orders.has_open_order(asset.id):
                continue
            created.append(self._orders.create_order(
                asset.id,
                OrderType.PREVENTIVE,
                f"Bảo trì định kỳ (đến hạn {schedule.next_due_date.strftime('%d/%m/%Y')})",
                schedule_id=schedule.id,
            ))
        return created
