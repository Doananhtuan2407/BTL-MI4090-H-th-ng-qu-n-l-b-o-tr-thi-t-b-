"""Nhà máy tạo thiết bị theo loại (mẫu Factory)."""
from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Tuple, Type

from maintenance.domain.equipment import (
    ElectronicDevice,
    EquipmentAsset,
    FieldSpec,
    ProductionMachine,
    Vehicle,
)
from maintenance.domain.exceptions import ValidationError


class AssetTypeInfo(NamedTuple):
    """Thông tin một loại thiết bị mà nhà máy hỗ trợ."""

    code: str
    label: str
    category: str
    extra_fields: Tuple[FieldSpec, ...]


class EquipmentFactory:
    """Tạo đối tượng thiết bị đúng lớp con từ mã loại hoặc từ dữ liệu lưu trữ.

    Thêm loại thiết bị mới chỉ cần viết lớp con rồi gọi register(), không sửa code đang chạy.
    """

    def __init__(self) -> None:
        self._registry: Dict[str, Type[EquipmentAsset]] = {}
        for asset_cls in (ProductionMachine, ElectronicDevice, Vehicle):
            self.register(asset_cls.TYPE_CODE, asset_cls)

    def register(self, type_code: str, asset_cls: Type[EquipmentAsset]) -> None:
        """Đăng ký một loại thiết bị."""
        if not type_code:
            raise ValidationError("Mã loại thiết bị không được để trống")
        self._registry[type_code] = asset_cls

    def describe_types(self) -> List[AssetTypeInfo]:
        """Danh sách loại thiết bị đang hỗ trợ (cho giao diện hiển thị)."""
        return [
            AssetTypeInfo(code, cls.LABEL or code, cls.CATEGORY, cls.EXTRA_FIELDS)
            for code, cls in self._registry.items()
        ]

    def create(self, type_code: str, **kwargs: Any) -> EquipmentAsset:
        """Tạo thiết bị mới từ các tham số khai báo."""
        asset_cls = self._get_class(type_code)
        try:
            return asset_cls(**kwargs)
        except TypeError as exc:
            raise ValidationError(f"Thiếu hoặc thừa thông tin khi tạo thiết bị: {exc}") from exc

    def from_dict(self, data: Dict[str, Any]) -> EquipmentAsset:
        """Dựng lại thiết bị từ dữ liệu lưu trữ."""
        asset_cls = self._get_class(data.get("type", ""))
        return asset_cls.from_dict(data)  # type: ignore[attr-defined]

    def _get_class(self, type_code: str) -> Type[EquipmentAsset]:
        try:
            return self._registry[type_code]
        except KeyError as exc:
            raise ValidationError(f"Loại thiết bị không được hỗ trợ: {type_code!r}") from exc
