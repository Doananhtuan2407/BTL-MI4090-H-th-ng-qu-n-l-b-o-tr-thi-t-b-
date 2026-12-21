"""Kiểm thử các mẫu thiết kế: Factory, Strategy, Observer, Repository."""
from __future__ import annotations

from datetime import date
from typing import ClassVar

import pytest

from maintenance.application.events import EventBus, NotificationCollector
from maintenance.application.factory import EquipmentFactory
from maintenance.application.interfaces import IEventListener
from maintenance.application.strategies import LeastLoadedStrategy, SpecialtyMatchStrategy, create_strategy
from maintenance.domain.equipment import EquipmentAsset, Vehicle
from maintenance.domain.events import DomainEvent
from maintenance.domain.exceptions import DuplicateError, NotFoundError, ValidationError
from maintenance.domain.technician import Technician
from maintenance.infrastructure.repositories import InMemoryRepository


def test_factory_creates_each_registered_type_and_rejects_unknown():
    factory = EquipmentFactory()
    asset = factory.create("vehicle", asset_id="EQ001", name="Xe", purchase_date=date(2024, 1, 1),
                           department_id="D", plate_number="29A-1")
    assert isinstance(asset, Vehicle)
    assert {t.code for t in factory.describe_types()} == {"production", "electronic", "vehicle"}
    with pytest.raises(ValidationError):
        factory.create("rocket", asset_id="EQ002")
    with pytest.raises(ValidationError):
        factory.create("vehicle", asset_id="EQ003")  # thiếu thông tin bắt buộc


def test_factory_can_be_extended_with_new_asset_type_without_editing_old_code():
    class MedicalDevice(EquipmentAsset):
        TYPE_CODE: ClassVar[str] = "medical"
        CATEGORY: ClassVar[str] = "medical"
        LABEL: ClassVar[str] = "Thiết bị y tế"

        def get_maintenance_interval_days(self) -> int:
            return 30

        def labor_rate_per_hour(self) -> float:
            return 200_000.0

        def describe_extra(self) -> str:
            return "Thiết bị y tế"

        def _extra_to_dict(self):
            return {}

        @classmethod
        def from_dict(cls, data):
            return cls(**cls._common_kwargs(data))

    factory = EquipmentFactory()
    factory.register("medical", MedicalDevice)
    asset = factory.create("medical", asset_id="EQ010", name="Máy siêu âm",
                           purchase_date=date(2025, 1, 1), department_id="D")
    assert asset.get_maintenance_interval_days() == 30
    assert factory.from_dict(asset.to_dict()).to_dict() == asset.to_dict()


def _techs():
    busy = Technician("T1", "Busy", "production", max_active_orders=3, active_order_count=2)
    free = Technician("T2", "Free", "production", max_active_orders=3, active_order_count=0)
    full = Technician("T3", "Full", "production", max_active_orders=1, active_order_count=1)
    other = Technician("T4", "Other", "electronic")
    return busy, free, full, other


def test_least_loaded_strategy_skips_full_and_prefers_fewest_orders():
    busy, free, full, other = _techs()
    asset = Vehicle("EQ1", "Xe", date(2024, 1, 1), "D", plate_number="X")
    assert LeastLoadedStrategy().choose([busy, free, full, other], asset) is free


def test_specialty_strategy_delegates_after_filtering_by_category():
    busy, free, full, other = _techs()
    asset = Vehicle("EQ1", "Xe", date(2024, 1, 1), "D", plate_number="X")
    assert SpecialtyMatchStrategy().choose([busy, free, other], asset) is None  # không ai chuyên xe
    assert create_strategy("least_loaded").choose([other], asset) is other
    with pytest.raises(ValidationError):
        create_strategy("random")


def test_event_bus_notifies_all_listeners_and_isolates_failures():
    class Broken(IEventListener):
        def on_event(self, event):
            raise RuntimeError("boom")

    bus, collector = EventBus(), NotificationCollector()
    bus.subscribe(Broken())
    bus.subscribe(collector)
    bus.publish(DomainEvent("X", "xin chào"))
    assert collector.pop_all() == ["xin chào"]
    assert collector.pop_all() == []


def test_in_memory_repository_contract():
    repo = InMemoryRepository()
    tech = Technician("T1", "An", "production")
    repo.add(tech)
    assert repo.exists("T1") and repo.get("T1") is tech
    with pytest.raises(DuplicateError):
        repo.add(Technician("T1", "Khác", "production"))
    repo.remove("T1")
    with pytest.raises(NotFoundError):
        repo.get("T1")
