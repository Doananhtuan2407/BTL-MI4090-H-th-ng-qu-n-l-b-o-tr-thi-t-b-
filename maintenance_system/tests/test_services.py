"""Kiểm thử luồng nghiệp vụ ở tầng dịch vụ."""
from __future__ import annotations

from datetime import date

import pytest

from maintenance.domain.enums import AssetStatus, OrderStatus, OrderType, Severity
from maintenance.domain.exceptions import (
    BusinessRuleError,
    DuplicateError,
    InsufficientStockError,
    NotFoundError,
)


def test_r7_only_one_open_order_per_asset(hub, seeded):
    machine = seeded["machine"]
    hub.orders.create_order(machine.id, OrderType.PREVENTIVE, "định kỳ")
    with pytest.raises(BusinessRuleError):
        hub.orders.create_order(machine.id, OrderType.CORRECTIVE, "sự cố")


def test_breakdown_creates_corrective_order_and_marks_asset_broken(hub, seeded):
    machine = seeded["machine"]
    report, order = hub.breakdowns.report_breakdown(machine.id, "Kêu to", Severity.HIGH)
    assert order.order_type is OrderType.CORRECTIVE and order.status is OrderStatus.OPEN
    assert report.handled and report.work_order_id == order.id
    assert hub.assets.get_asset(machine.id).status is AssetStatus.BROKEN
    assert any("gặp sự cố" in m for m in hub.notifications.pop_all())


def test_breakdown_rejected_leaves_no_partial_data(hub, seeded):
    machine = seeded["machine"]
    hub.breakdowns.report_breakdown(machine.id, "Lần 1")
    with pytest.raises(BusinessRuleError):
        hub.breakdowns.report_breakdown(machine.id, "Lần 2")
    assert len(hub.breakdowns.list_reports()) == 1


def test_full_corrective_flow(hub, seeded, clock_state):
    machine, bearing, tech = seeded["machine"], seeded["bearing"], seeded["tech_prod"]
    _, order = hub.breakdowns.report_breakdown(machine.id, "Hỏng vòng bi", Severity.HIGH)
    hub.orders.auto_assign(order.id)
    assert hub.catalog.get_technician(tech.id).active_order_count == 1
    hub.orders.start(order.id)
    assert hub.assets.get_asset(machine.id).status is AssetStatus.UNDER_MAINTENANCE
    hub.orders.use_part(order.id, bearing.id, 2)
    clock_state["today"] = date(2026, 12, 20)
    done = hub.orders.complete(order.id, labor_hours=2)
    assert done.status is OrderStatus.COMPLETED
    assert done.total_cost() == 2 * 150_000 + 2 * 50_000  # đơn giá công theo lớp ProductionMachine
    assert hub.assets.get_asset(machine.id).status is AssetStatus.ACTIVE
    assert hub.catalog.get_technician(tech.id).active_order_count == 0
    assert hub.inventory.get_part(bearing.id).stock_qty == 8
    assert any("400.000 đ" in m for m in hub.notifications.pop_all())  # thông báo định dạng tiền Việt


def test_use_part_with_insufficient_stock_changes_nothing(hub, seeded):
    machine, belt, tech = seeded["machine"], seeded["belt"], seeded["tech_prod"]
    _, order = hub.breakdowns.report_breakdown(machine.id, "Đứt dây")
    hub.orders.assign(order.id, tech.id)
    hub.orders.start(order.id)
    with pytest.raises(InsufficientStockError):
        hub.orders.use_part(order.id, belt.id, 5)
    assert hub.inventory.get_part(belt.id).stock_qty == 2
    assert hub.orders.get_order(order.id).usages == ()


def test_specialty_strategy_picks_matching_technician(hub, seeded):
    server = seeded["server"]
    _, order = hub.breakdowns.report_breakdown(server.id, "Quạt hỏng")
    assigned = hub.orders.auto_assign(order.id)
    assert assigned.technician_id == seeded["tech_elec"].id


def test_auto_assign_fails_when_no_suitable_technician(hub):
    dept = hub.catalog.add_department("Đội xe")
    truck = hub.assets.add_asset("vehicle", "Xe tải", date(2024, 1, 1), dept.id, plate_number="29C-1")
    _, order = hub.breakdowns.report_breakdown(truck.id, "Hỏng phanh")
    with pytest.raises(BusinessRuleError):
        hub.orders.auto_assign(order.id)
    assert hub.orders.get_order(order.id).status is OrderStatus.OPEN


def test_technician_limit_enforced_on_assignment(hub, seeded):
    tech = seeded["tech_prod"]  # tối đa 2 phiếu (theo config fixture)
    dept = seeded["dept"]
    extra = [hub.assets.add_asset("production", f"Máy {i}", date(2024, 1, 1), dept.id) for i in range(3)]
    orders = [hub.orders.create_order(a.id, OrderType.PREVENTIVE) for a in extra]
    hub.orders.assign(orders[0].id, tech.id)
    hub.orders.assign(orders[1].id, tech.id)
    with pytest.raises(BusinessRuleError):
        hub.orders.assign(orders[2].id, tech.id)
    assert hub.orders.get_order(orders[2].id).status is OrderStatus.OPEN


def test_generate_preventive_orders_for_due_schedules_only_once(hub, seeded, clock_state):
    machine, server = seeded["machine"], seeded["server"]
    hub.schedules.create_schedule(machine.id, last_done_date=date(2026, 9, 1))   # 90 ngày -> 30/11, đã đến hạn
    hub.schedules.create_schedule(server.id, last_done_date=date(2026, 12, 1))   # 180 ngày -> chưa đến hạn
    created = hub.schedules.generate_preventive_orders()
    assert [o.asset_id for o in created] == [machine.id]
    assert hub.schedules.generate_preventive_orders() == []  # đã có phiếu mở nên không sinh trùng


def test_completing_preventive_order_resets_schedule(hub, seeded, clock_state):
    machine, tech = seeded["machine"], seeded["tech_prod"]
    schedule = hub.schedules.create_schedule(machine.id, last_done_date=date(2026, 9, 1))
    (order,) = hub.schedules.generate_preventive_orders()
    hub.orders.assign(order.id, tech.id)
    hub.orders.start(order.id)
    hub.orders.complete(order.id, labor_hours=1)
    refreshed = hub.schedules.find_by_asset(machine.id)
    assert refreshed.last_done_date == clock_state["today"]
    assert refreshed.next_due_date == date(2027, 3, 18)


def test_duplicate_schedule_is_rejected(hub, seeded):
    hub.schedules.create_schedule(seeded["machine"].id)
    with pytest.raises(DuplicateError):
        hub.schedules.create_schedule(seeded["machine"].id)


def test_cannot_remove_asset_with_history_but_can_remove_clean_one(hub, seeded):
    machine, server = seeded["machine"], seeded["server"]
    hub.orders.create_order(machine.id, OrderType.PREVENTIVE)
    with pytest.raises(BusinessRuleError):
        hub.assets.remove_asset(machine.id)
    hub.assets.remove_asset(server.id)
    with pytest.raises(NotFoundError):
        hub.assets.get_asset(server.id)


def test_low_stock_event_is_published(hub, seeded):
    belt = seeded["belt"]  # tồn 2, ngưỡng 1
    machine, tech = seeded["machine"], seeded["tech_prod"]
    _, order = hub.breakdowns.report_breakdown(machine.id, "Đứt dây")
    hub.orders.assign(order.id, tech.id)
    hub.orders.start(order.id)
    hub.notifications.pop_all()
    hub.orders.use_part(order.id, belt.id, 1)
    assert any("Cảnh báo" in m for m in hub.notifications.pop_all())
    assert [p.id for p in hub.inventory.list_low_stock()] == [belt.id]


def test_reports_cost_by_asset_and_status_summary(hub, seeded):
    machine, tech = seeded["machine"], seeded["tech_prod"]
    _, order = hub.breakdowns.report_breakdown(machine.id, "Hỏng")
    hub.orders.assign(order.id, tech.id)
    hub.orders.start(order.id)
    hub.orders.complete(order.id, labor_hours=1)
    (row,) = hub.reports.completed_cost_by_asset()
    assert row.asset_id == machine.id and row.total_cost == 150_000
    assert hub.reports.order_status_summary()[OrderStatus.COMPLETED] == 1
    assert hub.reports.top_breakdown_assets()[0].breakdown_count == 1
    assert len(hub.reports.history_of_asset(machine.id)) == 1
