"""Dịch vụ quản lý thiết bị (Use Case 1)."""
from __future__ import annotations

from typing import Any, List, Optional

from maintenance.application.factory import AssetTypeInfo, EquipmentFactory
from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IRepository
from maintenance.domain.department import Department
from maintenance.domain.enums import AssetStatus
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.exceptions import BusinessRuleError
from maintenance.domain.schedule import MaintenanceSchedule
from maintenance.domain.work_order import WorkOrder


class AssetService:
    """Thêm, sửa, xóa, tìm kiếm thiết bị và đổi trạng thái."""

    def __init__(
        self,
        asset_repo: IRepository[EquipmentAsset],
        department_repo: IRepository[Department],
        order_repo: IRepository[WorkOrder],
        schedule_repo: IRepository[MaintenanceSchedule],
        factory: EquipmentFactory,
    ) -> None:
        self._assets = asset_repo
        self._departments = department_repo
        self._orders = order_repo
        self._schedules = schedule_repo
        self._factory = factory

    def asset_types(self) -> List[AssetTypeInfo]:
        """Các loại thiết bị có thể tạo."""
        return self._factory.describe_types()

    def add_asset(self, type_code: str, name: str, purchase_date: Any, department_id: str, **extra: Any) -> EquipmentAsset:
        """Thêm thiết bị mới thuộc một bộ phận đã tồn tại."""
        self._departments.get(department_id)  # báo NotFoundError nếu bộ phận không có
        asset = self._factory.create(
            type_code,
            asset_id=generate_id("EQ", [a.id for a in self._assets.get_all()]),
            name=name,
            purchase_date=purchase_date,
            department_id=department_id,
            **extra,
        )
        self._assets.add(asset)
        return asset

    def update_asset(self, asset_id: str, name: Optional[str] = None, department_id: Optional[str] = None) -> EquipmentAsset:
        """Cập nhật tên và/hoặc bộ phận của thiết bị."""
        asset = self._assets.get(asset_id)
        if department_id is not None:
            self._departments.get(department_id)
            asset.department_id = department_id
        if name is not None:
            asset.name = name
        self._assets.update(asset)
        return asset

    def change_status(self, asset_id: str, new_status: AssetStatus) -> EquipmentAsset:
        """Đổi trạng thái thiết bị (kiểm tra quy tắc chuyển trạng thái)."""
        asset = self._assets.get(asset_id)
        asset.change_status(new_status)
        self._assets.update(asset)
        return asset

    def remove_asset(self, asset_id: str) -> None:
        """Xóa thiết bị chưa từng có phiếu công việc (cùng lịch bảo trì của nó)."""
        self._assets.get(asset_id)
        if any(order.asset_id == asset_id for order in self._orders.get_all()):
            raise BusinessRuleError(
                f"Thiết bị {asset_id} đã có lịch sử bảo trì, không thể xóa. Hãy chuyển sang trạng thái thanh lý (RETIRED)"
            )
        for schedule in self._schedules.get_all():
            if schedule.asset_id == asset_id:
                self._schedules.remove(schedule.id)
        self._assets.remove(asset_id)

    def get_asset(self, asset_id: str) -> EquipmentAsset:
        return self._assets.get(asset_id)

    def list_assets(self) -> List[EquipmentAsset]:
        return self._assets.get_all()

    def search_assets(self, keyword: str) -> List[EquipmentAsset]:
        """Tìm theo mã, tên hoặc nhóm (không phân biệt hoa thường)."""
        key = keyword.strip().lower()
        return [
            a for a in self._assets.get_all()
            if key in a.id.lower() or key in a.name.lower() or key in a.category.lower()
        ]
