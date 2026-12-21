"""Các chiến lược phân công kỹ thuật viên (mẫu Strategy)."""
from __future__ import annotations

from typing import Dict, Optional, Sequence

from maintenance.application.interfaces import IAssignmentStrategy
from maintenance.domain.equipment import EquipmentAsset
from maintenance.domain.exceptions import ValidationError
from maintenance.domain.technician import Technician


class LeastLoadedStrategy(IAssignmentStrategy):
    """Chọn kỹ thuật viên còn nhận được việc và đang có ít phiếu nhất."""

    @property
    def name(self) -> str:
        return "least_loaded"

    def choose(self, technicians: Sequence[Technician], asset: EquipmentAsset) -> Optional[Technician]:
        eligible = [t for t in technicians if t.can_take_order()]
        return min(eligible, key=lambda t: (t.active_order_count, t.id), default=None)


class SpecialtyMatchStrategy(IAssignmentStrategy):
    """Chỉ xét kỹ thuật viên đúng chuyên môn, rồi ủy quyền cho chiến lược trong để chọn người."""

    def __init__(self, inner: Optional[IAssignmentStrategy] = None) -> None:
        self._inner = inner or LeastLoadedStrategy()

    @property
    def name(self) -> str:
        return "specialty"

    def choose(self, technicians: Sequence[Technician], asset: EquipmentAsset) -> Optional[Technician]:
        matched = [t for t in technicians if t.matches(asset.category)]
        return self._inner.choose(matched, asset)


_STRATEGIES: Dict[str, type] = {
    "least_loaded": LeastLoadedStrategy,
    "specialty": SpecialtyMatchStrategy,
}


def create_strategy(name: str) -> IAssignmentStrategy:
    """Tạo chiến lược theo tên trong file cấu hình."""
    try:
        return _STRATEGIES[name.strip().lower()]()
    except KeyError as exc:
        valid = ", ".join(sorted(_STRATEGIES))
        raise ValidationError(f"Chiến lược phân công không hợp lệ: {name!r} (hợp lệ: {valid})") from exc
