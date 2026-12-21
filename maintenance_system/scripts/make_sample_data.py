"""Tạo bộ dữ liệu mẫu trong data/sample bằng chính các dịch vụ của chương trình.

Chạy:  python scripts/make_sample_data.py
Dùng đồng hồ giả để dữ liệu mẫu có đủ tình huống: thiết bị đến hạn, sự cố đang xử lý, phiếu đã hoàn thành.
"""
from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from maintenance.bootstrap import build_hub  # noqa: E402
from maintenance.domain.enums import Severity  # noqa: E402
from maintenance.infrastructure.config import ConfigLoader  # noqa: E402


def main() -> None:
    sample_dir = ROOT / "data" / "sample"
    if sample_dir.exists():
        shutil.rmtree(sample_dir)
    sample_dir.mkdir(parents=True)

    config = ConfigLoader.load(base_dir=ROOT)
    config = type(config)(**{**config.__dict__, "data_dir": sample_dir})
    state = {"today": date(2026, 11, 1)}
    hub = build_hub(config, clock=lambda: state["today"])

    # --- Danh mục -------------------------------------------------------------
    workshop = hub.catalog.add_department("Xưởng sản xuất", "Khu A")
    server_room = hub.catalog.add_department("Phòng máy chủ", "Tầng 3")
    fleet = hub.catalog.add_department("Đội xe", "Bãi xe phía sau")
    for name, specialty in [
        ("Nguyễn Văn An", "production"),
        ("Trần Thị Bình", "electronic"),
        ("Lê Văn Cường", "vehicle"),
        ("Phạm Minh Dũng", "production"),
    ]:
        hub.catalog.add_technician(name, specialty)

    # --- Vật tư ---------------------------------------------------------------
    bearing = hub.inventory.add_part("Vòng bi 6204", 50, 45_000, 10)
    hub.inventory.add_part("Dây curoa B-52", 20, 120_000, 5)
    hub.inventory.add_part("Pin dự phòng UPS", 8, 850_000, 3)
    hub.inventory.add_part("Dầu nhớt máy", 30, 95_000, 10)
    hub.inventory.add_part("Má phanh xe tải", 12, 320_000, 4)

    # --- Thiết bị -------------------------------------------------------------
    cnc = hub.assets.add_asset("production", "Máy CNC Haas", date(2024, 3, 10), workshop.id, operating_hours=5400)
    press = hub.assets.add_asset("production", "Máy ép nhựa 200T", date(2023, 7, 1), workshop.id, operating_hours=8200)
    hub.assets.add_asset("electronic", "Máy chủ Dell R740", date(2024, 1, 15), server_room.id,
                         warranty_expiry=date(2027, 1, 15))
    ups = hub.assets.add_asset("electronic", "UPS APC 3kVA", date(2022, 5, 20), server_room.id)
    truck = hub.assets.add_asset("vehicle", "Xe tải Hyundai 2.5T", date(2021, 9, 9), fleet.id,
                                 plate_number="29C-123.45", mileage_km=85000)
    forklift = hub.assets.add_asset("vehicle", "Xe nâng Toyota", date(2023, 2, 2), fleet.id,
                                    plate_number="NX-0207", mileage_km=12000)

    # --- Lịch bảo trì (một số đã đến hạn vào cuối tháng 12/2026) ----------------
    hub.schedules.create_schedule(cnc.id, last_done_date=date(2026, 9, 1))
    hub.schedules.create_schedule(press.id, last_done_date=date(2026, 10, 20))
    hub.schedules.create_schedule("EQ003", last_done_date=date(2026, 7, 1))
    hub.schedules.create_schedule(ups.id, last_done_date=date(2026, 6, 1))
    hub.schedules.create_schedule(truck.id, last_done_date=date(2026, 8, 15))

    # --- Một phiếu sự cố đã hoàn thành (có vật tư và chi phí) -------------------
    state["today"] = date(2026, 11, 20)
    _, order = hub.breakdowns.report_breakdown(press.id, "Máy ép kêu to, rung mạnh", Severity.HIGH)
    hub.orders.auto_assign(order.id)
    state["today"] = date(2026, 11, 21)
    hub.orders.start(order.id)
    hub.orders.use_part(order.id, bearing.id, 4)
    state["today"] = date(2026, 11, 22)
    hub.orders.complete(order.id, labor_hours=6)

    # --- Một phiếu sự cố đã phân công, chưa xử lý -------------------------------
    state["today"] = date(2026, 12, 17)
    _, pending = hub.breakdowns.report_breakdown(forklift.id, "Xe nâng không lên được càng", Severity.MEDIUM)
    hub.orders.auto_assign(pending.id)

    hub.notifications.pop_all()
    print(f"Đã tạo dữ liệu mẫu trong {sample_dir}")


if __name__ == "__main__":
    main()
