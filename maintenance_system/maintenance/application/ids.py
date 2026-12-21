"""Sinh mã định danh dạng PREFIX + số thứ tự (EQ001, WO002...)."""
from __future__ import annotations

from typing import Iterable


def generate_id(prefix: str, existing_ids: Iterable[str], width: int = 3) -> str:
    """Trả về mã mới lớn hơn mọi mã hiện có cùng tiền tố."""
    highest = 0
    for existing in existing_ids:
        if existing.startswith(prefix):
            tail = existing[len(prefix):]
            if tail.isdigit():
                highest = max(highest, int(tail))
    return f"{prefix}{highest + 1:0{width}d}"
