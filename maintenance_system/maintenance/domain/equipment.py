"""Thiết bị và các loại thiết bị cụ thể (kế thừa + đa hình)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Any, ClassVar, Dict, NamedTuple, Optional, Set, Tuple

from .base import Entity
from .enums import AssetStatus
from .exceptions import BusinessRuleError
from .validators import (
    iso_or_none,
    optional_date,
    parse_enum,
    parse_iso_date,
    parse_optional_iso_date,
    require_date,
    require_non_negative,
    require_text,
)


class FieldSpec(NamedTuple):
    """Mô tả một thuộc tính bổ sung của loại thiết bị (để giao diện biết cần hỏi gì)."""

    key: str
    label: str
    kind: str  # "text" | "int" | "float" | "date"
    required: bool = True


# Quy tắc nghiệp vụ R6: các chuyển trạng thái hợp lệ của thiết bị.
_ALLOWED_TRANSITIONS: Dict[AssetStatus, Set[AssetStatus]] = {
    AssetStatus.ACTIVE: {AssetStatus.UNDER_MAINTENANCE, AssetStatus.BROKEN, AssetStatus.RETIRED},
    AssetStatus.BROKEN: {AssetStatus.UNDER_MAINTENANCE, AssetStatus.RETIRED},
    AssetStatus.UNDER_MAINTENANCE: {AssetStatus.ACTIVE, AssetStatus.BROKEN, AssetStatus.RETIRED},
    AssetStatus.RETIRED: set(),
}


def _fmt_date(value: Optional[date]) -> str:
    return value.strftime("%d/%m/%Y") if value else "-"


class EquipmentAsset(Entity, ABC):
    """Lớp trừu tượng: thiết bị cần bảo trì."""

    TYPE_CODE: ClassVar[str] = ""
    CATEGORY: ClassVar[str] = ""
    LABEL: ClassVar[str] = ""
    EXTRA_FIELDS: ClassVar[Tuple[FieldSpec, ...]] = ()

    def __init__(
        self,
        asset_id: str,
        name: str,
        purchase_date: date,
        department_id: str,
        status: AssetStatus = AssetStatus.ACTIVE,
    ) -> None:
        super().__init__(asset_id)
        self._name = require_text(name, "Tên thiết bị")
        self._purchase_date = require_date(purchase_date, "Ngày mua")
        self._department_id = require_text(department_id, "Mã bộ phận")
        self._status = parse_enum(AssetStatus, status, "Trạng thái thiết bị")

    # ---- truy cập (đóng gói) -------------------------------------------------
    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = require_text(value, "Tên thiết bị")

    @property
    def purchase_date(self) -> date:
        return self._purchase_date

    @property
    def department_id(self) -> str:
        return self._department_id

    @department_id.setter
    def department_id(self, value: str) -> None:
        self._department_id = require_text(value, "Mã bộ phận")

    @property
    def status(self) -> AssetStatus:
        return self._status

    @property
    def category(self) -> str:
        """Nhóm chuyên môn cần để bảo trì (so khớp với chuyên môn kỹ thuật viên)."""
        return self.CATEGORY

    # ---- hành vi đa hình ------------------------------------------------------
    @abstractmethod
    def get_maintenance_interval_days(self) -> int:
        """Chu kỳ bảo trì định kỳ mặc định (ngày) của loại thiết bị."""

    @abstractmethod
    def labor_rate_per_hour(self) -> float:
        """Đơn giá nhân công bảo trì theo giờ của loại thiết bị."""

    @abstractmethod
    def describe_extra(self) -> str:
        """Mô tả thông tin riêng của loại thiết bị."""

    @abstractmethod
    def _extra_to_dict(self) -> Dict[str, Any]:
        """Thuộc tính riêng của lớp con khi lưu trữ."""

    # ---- quy tắc nghiệp vụ R6 ------------------------------------------------
    def change_status(self, new_status: AssetStatus) -> None:
        """Đổi trạng thái theo bảng chuyển trạng thái hợp lệ."""
        new_status = parse_enum(AssetStatus, new_status, "Trạng thái thiết bị")
        if new_status is self._status:
            return
        if new_status not in _ALLOWED_TRANSITIONS[self._status]:
            raise BusinessRuleError(
                f"Không thể chuyển thiết bị {self.id} từ {self._status.value} sang {new_status.value}"
            )
        self._status = new_status

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "type": self.TYPE_CODE,
            "asset_id": self.id,
            "name": self._name,
            "purchase_date": self._purchase_date.isoformat(),
            "department_id": self._department_id,
            "status": self._status.value,
        }
        data.update(self._extra_to_dict())
        return data

    @staticmethod
    def _common_kwargs(data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "asset_id": data["asset_id"],
            "name": data["name"],
            "purchase_date": parse_iso_date(data["purchase_date"], "Ngày mua"),
            "department_id": data["department_id"],
            "status": data.get("status", AssetStatus.ACTIVE.value),
        }


class ProductionMachine(EquipmentAsset):
    """Máy móc sản xuất."""

    TYPE_CODE = "production"
    CATEGORY = "production"
    LABEL = "Máy móc sản xuất"
    EXTRA_FIELDS = (FieldSpec("operating_hours", "Số giờ vận hành", "float", False),)

    def __init__(
        self,
        asset_id: str,
        name: str,
        purchase_date: date,
        department_id: str,
        status: AssetStatus = AssetStatus.ACTIVE,
        operating_hours: float = 0.0,
    ) -> None:
        super().__init__(asset_id, name, purchase_date, department_id, status)
        self._operating_hours = require_non_negative(operating_hours, "Số giờ vận hành")

    @property
    def operating_hours(self) -> float:
        return self._operating_hours

    def get_maintenance_interval_days(self) -> int:
        return 90

    def labor_rate_per_hour(self) -> float:
        return 150_000.0

    def describe_extra(self) -> str:
        return f"Giờ vận hành: {self._operating_hours:g}"

    def _extra_to_dict(self) -> Dict[str, Any]:
        return {"operating_hours": self._operating_hours}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProductionMachine":
        return cls(**cls._common_kwargs(data), operating_hours=data.get("operating_hours", 0.0))


class ElectronicDevice(EquipmentAsset):
    """Thiết bị điện tử / công nghệ thông tin."""

    TYPE_CODE = "electronic"
    CATEGORY = "electronic"
    LABEL = "Thiết bị điện tử"
    EXTRA_FIELDS = (FieldSpec("warranty_expiry", "Ngày hết hạn bảo hành", "date", False),)

    def __init__(
        self,
        asset_id: str,
        name: str,
        purchase_date: date,
        department_id: str,
        status: AssetStatus = AssetStatus.ACTIVE,
        warranty_expiry: Optional[date] = None,
    ) -> None:
        super().__init__(asset_id, name, purchase_date, department_id, status)
        self._warranty_expiry = optional_date(warranty_expiry, "Ngày hết hạn bảo hành")

    @property
    def warranty_expiry(self) -> Optional[date]:
        return self._warranty_expiry

    def is_under_warranty(self, today: date) -> bool:
        """Còn trong thời hạn bảo hành hay không."""
        return self._warranty_expiry is not None and today <= self._warranty_expiry

    def get_maintenance_interval_days(self) -> int:
        return 180

    def labor_rate_per_hour(self) -> float:
        return 100_000.0

    def describe_extra(self) -> str:
        return f"Bảo hành đến: {_fmt_date(self._warranty_expiry)}"

    def _extra_to_dict(self) -> Dict[str, Any]:
        return {"warranty_expiry": iso_or_none(self._warranty_expiry)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ElectronicDevice":
        warranty = parse_optional_iso_date(data.get("warranty_expiry"), "Ngày hết hạn bảo hành")
        return cls(**cls._common_kwargs(data), warranty_expiry=warranty)


class Vehicle(EquipmentAsset):
    """Phương tiện vận chuyển."""

    TYPE_CODE = "vehicle"
    CATEGORY = "vehicle"
    LABEL = "Phương tiện"
    EXTRA_FIELDS = (
        FieldSpec("plate_number", "Biển số", "text", True),
        FieldSpec("mileage_km", "Số km đã chạy", "float", False),
    )

    def __init__(
        self,
        asset_id: str,
        name: str,
        purchase_date: date,
        department_id: str,
        status: AssetStatus = AssetStatus.ACTIVE,
        plate_number: str = "",
        mileage_km: float = 0.0,
    ) -> None:
        super().__init__(asset_id, name, purchase_date, department_id, status)
        self._plate_number = require_text(plate_number, "Biển số")
        self._mileage_km = require_non_negative(mileage_km, "Số km đã chạy")

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def mileage_km(self) -> float:
        return self._mileage_km

    def get_maintenance_interval_days(self) -> int:
        return 120

    def labor_rate_per_hour(self) -> float:
        return 120_000.0

    def describe_extra(self) -> str:
        return f"Biển số: {self._plate_number}, đã chạy {self._mileage_km:g} km"

    def _extra_to_dict(self) -> Dict[str, Any]:
        return {"plate_number": self._plate_number, "mileage_km": self._mileage_km}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Vehicle":
        return cls(
            **cls._common_kwargs(data),
            plate_number=data["plate_number"],
            mileage_km=data.get("mileage_km", 0.0),
        )
