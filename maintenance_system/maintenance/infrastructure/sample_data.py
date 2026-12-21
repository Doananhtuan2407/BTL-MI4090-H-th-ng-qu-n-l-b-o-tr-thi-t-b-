"""Sao chép dữ liệu mẫu vào thư mục dữ liệu chạy chương trình."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import List

from maintenance.domain.exceptions import StorageError


def copy_sample_data(sample_dir: Path, data_dir: Path, overwrite: bool = False) -> List[str]:
    """Copy các file *.json mẫu; mặc định không ghi đè file đã có. Trả về danh sách file đã copy."""
    sample_dir, data_dir = Path(sample_dir), Path(data_dir)
    if not sample_dir.is_dir():
        raise StorageError(f"Không tìm thấy thư mục dữ liệu mẫu: {sample_dir}")
    copied: List[str] = []
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        for source in sorted(sample_dir.glob("*.json")):
            target = data_dir / source.name
            if target.exists() and not overwrite:
                continue
            shutil.copy2(source, target)
            copied.append(source.name)
    except OSError as exc:
        raise StorageError(f"Không sao chép được dữ liệu mẫu: {exc}") from exc
    return copied
