"""Kiểm thử lưu trữ JSON, cấu hình và dữ liệu mẫu."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from maintenance.bootstrap import build_hub
from maintenance.domain.exceptions import ConfigError, StorageError
from maintenance.domain.technician import Technician
from maintenance.infrastructure.config import ConfigLoader
from maintenance.infrastructure.repositories import JsonRepository
from maintenance.infrastructure.sample_data import copy_sample_data

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_json_repository_persists_and_reloads(tmp_path):
    path = tmp_path / "technicians.json"
    repo = JsonRepository(path, Technician.from_dict)
    repo.add(Technician("TECH001", "Nguyễn Văn An", "production"))
    reloaded = JsonRepository(path, Technician.from_dict)
    assert reloaded.get("TECH001").name == "Nguyễn Văn An"
    assert "Nguyễn Văn An" in path.read_text(encoding="utf-8")  # lưu UTF-8 đọc được


def test_json_repository_reports_corrupt_file_as_storage_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{ không phải json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonRepository(path, Technician.from_dict)
    path.write_text(json.dumps([{"technician_id": "T1"}]), encoding="utf-8")
    with pytest.raises(StorageError):
        JsonRepository(path, Technician.from_dict)


def test_hub_data_survives_restart(config):
    hub1 = build_hub(config)
    dept = hub1.catalog.add_department("Xưởng B")
    hub1.assets.add_asset("production", "Máy phay", date(2024, 5, 5), dept.id, operating_hours=10)
    hub2 = build_hub(config)  # mô phỏng mở lại chương trình
    assert [a.name for a in hub2.assets.list_assets()] == ["Máy phay"]


def test_config_loader_resolves_relative_paths_against_base_dir(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "settings.ini").write_text(
        "[paths]\ndata_dir = mydata\n[business]\nmax_active_orders = 5\n[assignment]\nstrategy = least_loaded\n",
        encoding="utf-8",
    )
    cfg = ConfigLoader.load(base_dir=tmp_path)
    assert cfg.data_dir == tmp_path / "mydata"
    assert cfg.max_active_orders == 5 and cfg.assignment_strategy == "least_loaded"


def test_config_loader_uses_defaults_when_file_missing_and_rejects_bad_values(tmp_path):
    cfg = ConfigLoader.load(base_dir=tmp_path)
    assert cfg.data_dir == tmp_path / "data" and cfg.max_active_orders == 3
    bad = tmp_path / "bad.ini"
    bad.write_text("[business]\nmax_active_orders = abc\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        ConfigLoader.load(str(bad), base_dir=tmp_path)
    bad.write_text("[business]\nmax_active_orders = 0\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        ConfigLoader.load(str(bad), base_dir=tmp_path)


def test_sample_data_in_repo_loads_and_is_consistent(tmp_path):
    cfg = ConfigLoader.load(base_dir=PROJECT_ROOT)
    target = tmp_path / "data"
    copied = copy_sample_data(cfg.sample_dir, target)
    assert len(copied) == 7
    assert copy_sample_data(cfg.sample_dir, target) == []  # không ghi đè khi đã có
    hub = build_hub(type(cfg)(**{**cfg.__dict__, "data_dir": target}))
    assert len(hub.assets.list_assets()) >= 6
    assert len(hub.orders.list_orders()) >= 2
    assert hub.schedules.list_due(date(2026, 12, 18))  # mẫu có thiết bị đến hạn
    assert hub.reports.total_maintenance_cost() > 0


def test_copy_sample_data_missing_dir_raises(tmp_path):
    with pytest.raises(StorageError):
        copy_sample_data(tmp_path / "nope", tmp_path / "data")
