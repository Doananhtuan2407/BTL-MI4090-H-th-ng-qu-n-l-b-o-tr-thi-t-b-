"""Fixture dùng chung cho các bài kiểm thử."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Dict

import pytest

from maintenance.application.hub import ServiceHub
from maintenance.bootstrap import build_hub, memory_repository_factory
from maintenance.infrastructure.config import AppConfig


@pytest.fixture
def clock_state() -> Dict[str, date]:
    """Đồng hồ giả: test đổi ngày bằng clock_state['today']."""
    return {"today": date(2026, 12, 18)}


@pytest.fixture
def config(tmp_path: Path) -> AppConfig:
    return AppConfig(
        base_dir=tmp_path,
        data_dir=tmp_path / "data",
        sample_dir=tmp_path / "sample",
        log_file=tmp_path / "logs" / "test.log",
        max_active_orders=2,
        default_min_stock=3,
        assignment_strategy="specialty",
    )


@pytest.fixture
def hub(config: AppConfig, clock_state: Dict[str, date]) -> ServiceHub:
    return build_hub(config, memory_repository_factory, lambda: clock_state["today"])


@pytest.fixture
def seeded(hub: ServiceHub):
    """Một bộ dữ liệu nhỏ: 1 bộ phận, 2 kỹ thuật viên, 2 thiết bị, 2 vật tư."""
    dept = hub.catalog.add_department("Xưởng A", "Khu 1")
    tech_prod = hub.catalog.add_technician("An", "production")
    tech_elec = hub.catalog.add_technician("Bình", "electronic")
    machine = hub.assets.add_asset("production", "Máy tiện", date(2024, 1, 1), dept.id, operating_hours=100)
    server = hub.assets.add_asset("electronic", "Máy chủ", date(2024, 2, 1), dept.id)
    bearing = hub.inventory.add_part("Vòng bi", 10, 50_000, 3)
    belt = hub.inventory.add_part("Dây curoa", 2, 100_000, 1)
    hub.notifications.pop_all()
    return {
        "dept": dept, "tech_prod": tech_prod, "tech_elec": tech_elec,
        "machine": machine, "server": server, "bearing": bearing, "belt": belt,
    }
