"""Các interface (hợp đồng) mà tầng nghiệp vụ phụ thuộc vào.
Tầng hạ tầng/giao diện cài đặt các interface này, nhờ vậy có thể đổi nơi lưu trữ,
chiến lược phân công hay cách nhận thông báo mà không phải sửa code nghiệp vụ.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, List, Optional, Sequence, TypeVar

from maintenance.domain.base import Entity
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.events import DomainEvent
from maintenance.domain.technician import Technician

T = TypeVar("T", bound=Entity)


class IRepository(ABC, Generic[T]):
    """Kho lưu trữ thực thể (mẫu Repository)."""

    @abstractmethod
    def add(self, entity: T) -> None:
        """Thêm mới; báo DuplicateError nếu trùng mã."""

    @abstractmethod
    def get(self, entity_id: str) -> T:
        """Lấy theo mã; báo NotFoundError nếu không có."""

    @abstractmethod
    def get_all(self) -> List[T]:
        """Lấy toàn bộ theo thứ tự thêm vào."""

    @abstractmethod
    def update(self, entity: T) -> None:
        """Lưu thay đổi của thực thể đã có."""

    @abstractmethod
    def remove(self, entity_id: str) -> None:
        """Xóa theo mã."""

    @abstractmethod
    def exists(self, entity_id: str) -> bool:
        """Kiểm tra tồn tại."""


class IAssignmentStrategy(ABC):
    """Chiến lược chọn kỹ thuật viên cho một thiết bị (mẫu Strategy)."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Tên chiến lược (dùng trong file cấu hình)."""

    @abstractmethod
    def choose(self, technicians: Sequence[Technician], asset: EquipmentAsset) -> Optional[Technician]:
        """Trả về kỹ thuật viên phù hợp hoặc None nếu không có."""


class IEventListener(ABC):
    """Bên quan sát sự kiện hệ thống (mẫu Observer)."""

    @abstractmethod
    def on_event(self, event: DomainEvent) -> None:
        """Được gọi khi có sự kiện mới."""
