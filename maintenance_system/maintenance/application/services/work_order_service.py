"""Dịch vụ xử lý phiếu công việc (Use Case 4)."""
from __future__ import annotations

from datetime import date
from typing import Callable, List, Optional

from maintenance.application.events import EventBus
from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IAssignmentStrategy, IRepository
from maintenance.application.services.inventory_service import InventoryService
from maintenance.domain.enums import AssetStatus, OrderStatus, OrderType
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.events import DomainEvent, EventName
from maintenance.domain.exceptions import BusinessRuleError
from maintenance.domain.schedule import MaintenanceSchedule
from maintenance.domain.technician import Technician
from maintenance.domain.validators import require_non_negative
from maintenance.domain.work_order import WorkOrder


class WorkOrderService:
    """Tạo phiếu, phân công, bắt đầu, dùng vật tư, hoàn thành và hủy phiếu."""

    def __init__(
        self,
        order_repo: IRepository[WorkOrder],
        asset_repo: IRepository[EquipmentAsset],
        technician_repo: IRepository[Technician],
        schedule_repo: IRepository[MaintenanceSchedule],
        inventory_service: InventoryService,
        strategy: IAssignmentStrategy,
        event_bus: EventBus,
        clock: Callable[[], date] = date.today,
    ) -> None:
        self._orders = order_repo
        self._assets = asset_repo
        self._technicians = technician_repo
        self._schedules = schedule_repo
        self._inventory = inventory_service
        self._strategy = strategy
        self._events = event_bus
        self._clock = clock

    # ---- tạo phiếu ------------------------------------------------------------
    def has_open_order(self, asset_id: str) -> bool:
        return any(o.asset_id == asset_id and o.is_open for o in self._orders.get_all())

    def create_order(
        self,
        asset_id: str,
        order_type: OrderType,
        description: str = "",
        source_report_id: Optional[str] = None,
        schedule_id: Optional[str] = None,
    ) -> WorkOrder:
        """Tạo phiếu mới. Quy tắc R7: mỗi thiết bị chỉ có tối đa một phiếu đang mở."""
        asset = self._assets.get(asset_id)
        if asset.status is AssetStatus.RETIRED:
            raise BusinessRuleError(f"Thiết bị {asset_id} đã thanh lý, không thể tạo phiếu")
        if self.has_open_order(asset_id):
            raise BusinessRuleError(
                f"Thiết bị {asset_id} đã có phiếu đang mở, hãy hoàn thành hoặc hủy phiếu đó trước"
            )
        order = WorkOrder(
            generate_id("WO", [o.id for o in self._orders.get_all()]),
            asset_id,
            order_type,
            self._clock(),
            description,
            source_report_id=source_report_id,
            schedule_id=schedule_id,
        )
        self._orders.add(order)
        self._events.publish(DomainEvent(
            EventName.ORDER_CREATED,
            f"Đã tạo phiếu {order.id} cho thiết bị {asset.name}",
            {"order_id": order.id},
        ))
        return order

    # ---- phân công ------------------------------------------------------------
    def auto_assign(self, order_id: str) -> WorkOrder:
        """Phân công tự động theo chiến lược đã cấu hình (ủy quyền cho IAssignmentStrategy)."""
        order = self._orders.get(order_id)
        asset = self._assets.get(order.asset_id)
        chosen = self._strategy.choose(self._technicians.get_all(), asset)
        if chosen is None:
            raise BusinessRuleError(
                f"Không có kỹ thuật viên phù hợp cho thiết bị {asset.name} (chiến lược: {self._strategy.name})"
            )
        return self._do_assign(order, chosen)

    def assign(self, order_id: str, technician_id: str) -> WorkOrder:
        """Phân công thủ công."""
        order = self._orders.get(order_id)
        technician = self._technicians.get(technician_id)
        return self._do_assign(order, technician)

    def _do_assign(self, order: WorkOrder, technician: Technician) -> WorkOrder:
        technician.take_order()  # quy tắc R3
        try:
            order.assign(technician.id)
        except BusinessRuleError:
            technician.release_order()
            raise
        self._technicians.update(technician)
        self._orders.update(order)
        self._events.publish(DomainEvent(
            EventName.ORDER_ASSIGNED,
            f"Phiếu {order.id} được giao cho {technician.name}",
            {"order_id": order.id, "technician_id": technician.id},
        ))
        return order

    # ---- xử lý ----------------------------------------------------------------
    def start(self, order_id: str, start_date: Optional[date] = None) -> WorkOrder:
        """Bắt đầu xử lý: phiếu sang IN_PROGRESS, thiết bị sang UNDER_MAINTENANCE."""
        order = self._orders.get(order_id)
        asset = self._assets.get(order.asset_id)
        if asset.status is AssetStatus.RETIRED:
            raise BusinessRuleError(f"Thiết bị {asset.id} đã thanh lý, không thể bảo trì")
        order.start(start_date or self._clock())
        asset.change_status(AssetStatus.UNDER_MAINTENANCE)
        self._orders.update(order)
        self._assets.update(asset)
        return order

    def use_part(self, order_id: str, part_id: str, quantity: int) -> WorkOrder:
        """Dùng vật tư cho phiếu: kiểm tra phiếu trước, rồi mới trừ kho."""
        order = self._orders.get(order_id)
        order.ensure_can_use_parts()
        usage = self._inventory.issue_part(part_id, quantity)
        order.add_part_usage(usage)
        self._orders.update(order)
        return order

    def complete(self, order_id: str, labor_hours: float, end_date: Optional[date] = None) -> WorkOrder:
        """Hoàn thành phiếu; chi phí nhân công = số giờ x đơn giá theo loại thiết bị."""
        hours = require_non_negative(labor_hours, "Số giờ công")
        order = self._orders.get(order_id)
        asset = self._assets.get(order.asset_id)
        end = end_date or self._clock()
        if asset.status is not AssetStatus.UNDER_MAINTENANCE:
            asset.change_status(AssetStatus.UNDER_MAINTENANCE)  # kiểm tra hợp lệ trước khi đóng phiếu
        order.complete(end, hours * asset.labor_rate_per_hour())
        asset.change_status(AssetStatus.ACTIVE)
        self._release_technician(order)
        self._refresh_schedule(order, end)
        self._orders.update(order)
        self._assets.update(asset)
        self._events.publish(DomainEvent(
            EventName.ORDER_COMPLETED,
            f"Phiếu {order.id} hoàn thành, tổng chi phí {self._money(order.total_cost())}",
            {"order_id": order.id, "cost": order.total_cost()},
        ))
        return order

    def cancel(self, order_id: str) -> WorkOrder:
        """Hủy phiếu chưa bắt đầu xử lý."""
        order = self._orders.get(order_id)
        order.cancel()
        self._release_technician(order)
        self._orders.update(order)
        return order

    @staticmethod
    def _money(value: float) -> str:
        return f"{value:,.0f}".replace(",", ".") + " đ"

    def _release_technician(self, order: WorkOrder) -> None:
        if order.technician_id:
            technician = self._technicians.get(order.technician_id)
            technician.release_order()
            self._technicians.update(technician)

    def _refresh_schedule(self, order: WorkOrder, done_date: date) -> None:
        """Bảo trì định kỳ xong thì cập nhật ngày bảo trì gần nhất của lịch."""
        if order.order_type is not OrderType.PREVENTIVE:
            return
        for schedule in self._schedules.get_all():
            if schedule.asset_id == order.asset_id and done_date >= schedule.last_done_date:
                schedule.mark_done(done_date)
                self._schedules.update(schedule)

    # ---- truy vấn -------------------------------------------------------------
    def get_order(self, order_id: str) -> WorkOrder:
        return self._orders.get(order_id)

    def list_orders(self, status: Optional[OrderStatus] = None) -> List[WorkOrder]:
        orders = self._orders.get_all()
        if status is None:
            return orders
        return [o for o in orders if o.status is status]
