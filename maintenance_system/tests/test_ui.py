"""Kiểm thử giao diện console bằng đầu vào giả lập (không cần gõ phím)."""
from __future__ import annotations

from typing import List

from maintenance.domain.enums import AssetStatus, OrderStatus
from maintenance.presentation.console_app import ConsoleApp
from maintenance.presentation.console_io import ConsoleIO


def run_script(hub, inputs: List[str]) -> str:
    queue = iter(inputs)
    output: List[str] = []

    def fake_input(prompt: str) -> str:
        output.append(prompt)
        try:
            return next(queue)
        except StopIteration:
            raise EOFError

    ConsoleApp(hub, ConsoleIO(fake_input, output.append)).run()
    return "\n".join(output)


def test_ui_breakdown_flow_creates_assigned_order(hub, seeded):
    # 3 = Ghi nhận sự cố; chọn thiết bị số 1; mô tả; mức độ 3 (Cao); đồng ý tự động phân công; 0 = thoát
    text = run_script(hub, ["3", "1", "Máy tiện kêu to", "3", "y", "0"])
    (order,) = hub.orders.list_orders()
    assert order.status is OrderStatus.ASSIGNED
    assert hub.assets.get_asset(seeded["machine"].id).status is AssetStatus.BROKEN
    assert "Đã ghi nhận sự cố" in text


def test_ui_shows_business_error_instead_of_crashing(hub, seeded):
    # Báo sự cố hai lần cho cùng thiết bị: lần 2 vi phạm R7, giao diện phải báo lỗi và vẫn chạy tiếp
    text = run_script(hub, ["3", "1", "Lần 1", "2", "n", "3", "1", "Lần 2", "2", "n", "0"])
    assert "[Lỗi]" in text and "Tạm biệt" in text
    assert len(hub.orders.list_orders()) == 1


def test_ui_handles_end_of_input_gracefully(hub):
    assert "Tạm biệt" in run_script(hub, [])


def test_ui_statistics_menu_runs_on_empty_data(hub):
    text = run_script(hub, ["6", "3", "0", "0"])
    assert "Mới tạo" in text  # bảng tổng hợp phiếu theo trạng thái
