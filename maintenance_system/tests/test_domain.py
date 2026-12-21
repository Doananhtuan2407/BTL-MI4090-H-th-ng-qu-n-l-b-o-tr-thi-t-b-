"""Kiểm thử các lớp thực thể và quy tắc nghiệp vụ R1-R6."""
from __future__ import annotations

from datetime import date

import pytest

from maintenance.domain.enums import AssetStatus, OrderStatus, OrderType
from maintenance.domain.equipment import ElectronicDevice, ProductionMachine, Vehicle
from maintenance.domain.exceptions import BusinessRuleError, InsufficientStockError, ValidationError
from maintenance.domain.schedule import MaintenanceSchedule
from maintenance.domain.spare_part import SparePart, SparePartUsage
from maintenance.domain.technician import Technician
from maintenance.domain.work_order import WorkOrder


def make_order(**kwargs) -> WorkOrder:
    return WorkOrder("WO001", "EQ001", OrderType.CORRECTIVE, date(2026, 12, 1), "test", **kwargs)


def test_r1_next_due_date_is_last_done_plus_interval():
    schedule = MaintenanceSchedule("SCH001", "EQ001", 90, date(2026, 9, 1))
    assert schedule.calc_next_due_date() == date(2026, 11, 30)
    assert schedule.is_due(date(2026, 11, 30))
    assert not schedule.is_due(date(2026, 11, 29))
    assert schedule.days_until_due(date(2026, 11, 20)) == 10


def test_r2_issue_more_than_stock_raises_and_keeps_stock():
    part = SparePart("PART001", "Vòng bi", 5, 1000)
    with pytest.raises(InsufficientStockError):
        part.issue(6)
    assert part.stock_qty == 5
    part.issue(5)
    assert part.stock_qty == 0 and part.is_low_stock()


def test_r3_technician_cannot_exceed_max_active_orders():
    tech = Technician("TECH001", "An", "production", max_active_orders=2)
    tech.take_order()
    tech.take_order()
    assert not tech.can_take_order()
    with pytest.raises(BusinessRuleError):
        tech.take_order()
    tech.release_order()
    assert tech.can_take_order()


def test_r4_completed_order_is_immutable():
    order = make_order()
    order.assign("TECH001")
    order.start(date(2026, 12, 2))
    order.complete(date(2026, 12, 3), 100_000)
    with pytest.raises(BusinessRuleError):
        order.add_part_usage(SparePartUsage("PART001", 1, 1000))
    with pytest.raises(BusinessRuleError):
        order.cancel()
    with pytest.raises(BusinessRuleError):
        order.assign("TECH002")


def test_r5_total_cost_is_labor_plus_parts():
    order = make_order()
    order.assign("TECH001")
    order.start(date(2026, 12, 2))
    order.add_part_usage(SparePartUsage("PART001", 2, 50_000))
    order.add_part_usage(SparePartUsage("PART002", 1, 30_000))
    order.complete(date(2026, 12, 3), 200_000)
    assert order.total_cost() == 200_000 + 100_000 + 30_000


def test_r6_invalid_asset_status_transitions():
    machine = ProductionMachine("EQ001", "Máy", date(2024, 1, 1), "DEP001")
    machine.change_status(AssetStatus.BROKEN)
    with pytest.raises(BusinessRuleError):  # hỏng không được quay thẳng về hoạt động
        machine.change_status(AssetStatus.ACTIVE)
    machine.change_status(AssetStatus.UNDER_MAINTENANCE)
    machine.change_status(AssetStatus.RETIRED)
    with pytest.raises(BusinessRuleError):  # đã thanh lý thì khóa
        machine.change_status(AssetStatus.ACTIVE)


def test_polymorphism_each_asset_type_has_own_interval_and_rate():
    assets = [
        ProductionMachine("EQ001", "A", date(2024, 1, 1), "D"),
        ElectronicDevice("EQ002", "B", date(2024, 1, 1), "D"),
        Vehicle("EQ003", "C", date(2024, 1, 1), "D", plate_number="29A-1"),
    ]
    assert [a.get_maintenance_interval_days() for a in assets] == [90, 180, 120]
    assert len({a.labor_rate_per_hour() for a in assets}) == 3


def test_validation_rejects_bad_input():
    with pytest.raises(ValidationError):
        ProductionMachine("EQ001", "   ", date(2024, 1, 1), "D")
    with pytest.raises(ValidationError):
        SparePart("P1", "x", -1, 10)
    with pytest.raises(ValidationError):
        MaintenanceSchedule("S1", "EQ1", 0, date(2026, 1, 1))
    with pytest.raises(ValidationError):
        Vehicle("EQ003", "C", date(2024, 1, 1), "D", plate_number="")


def test_order_lifecycle_must_follow_order():
    order = make_order()
    with pytest.raises(BusinessRuleError):
        order.start(date(2026, 12, 2))  # chưa phân công
    order.assign("TECH001")
    assert order.status is OrderStatus.ASSIGNED
    with pytest.raises(BusinessRuleError):
        order.add_part_usage(SparePartUsage("PART001", 1, 1))  # chưa bắt đầu xử lý


def test_work_order_roundtrip_through_dict():
    order = make_order()
    order.assign("TECH001")
    order.start(date(2026, 12, 2))
    order.add_part_usage(SparePartUsage("PART001", 2, 50_000))
    clone = WorkOrder.from_dict(order.to_dict())
    assert clone.to_dict() == order.to_dict()
    assert clone.total_cost() == order.total_cost()
