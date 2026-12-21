"""Điểm vào chương trình: python main.py [--config FILE] [--sample [--force]]"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from maintenance import __version__
from maintenance.bootstrap import build_hub
from maintenance.domain.exceptions import ConfigError, MaintenanceError, StorageError
from maintenance.infrastructure.config import ConfigLoader
from maintenance.infrastructure.logging_setup import setup_logging
from maintenance.infrastructure.sample_data import copy_sample_data
from maintenance.presentation.console_app import ConsoleApp
from maintenance.presentation.console_io import ConsoleIO


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Hệ thống quản lý bảo trì thiết bị")
    parser.add_argument("--config", help="đường dẫn file cấu hình settings.ini")
    parser.add_argument("--sample", action="store_true", help="nạp dữ liệu mẫu vào thư mục dữ liệu")
    parser.add_argument("--force", action="store_true", help="kèm --sample: ghi đè dữ liệu hiện có")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    for stream in (sys.stdout, sys.stdin):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, OSError):
            pass
    args = parse_args(argv)
    try:
        config = ConfigLoader.load(args.config)
        setup_logging(config.log_file)
        if args.sample:
            copied = copy_sample_data(config.sample_dir, config.data_dir, overwrite=args.force)
            if copied:
                print(f"Đã nạp dữ liệu mẫu: {', '.join(copied)}")
            else:
                print("Dữ liệu đã có sẵn nên không nạp mẫu (dùng thêm --force để ghi đè).")
        hub = build_hub(config)
    except (ConfigError, StorageError) as exc:
        print(f"[Lỗi khởi động] {exc}")
        return 2
    except MaintenanceError as exc:
        print(f"[Lỗi] {exc}")
        return 1
    ConsoleApp(hub, ConsoleIO()).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
