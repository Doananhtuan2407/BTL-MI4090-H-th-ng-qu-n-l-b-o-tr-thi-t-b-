"""Hàm kiểm tra dữ liệu hợp lệ dùng chung cho các thực thể."""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Optional, Type, TypeVar

from .exceptions import ValidationError

E = TypeVar("E", bound=Enum)


def require_text(value: Any, field_name: str) -> str:
    """Chuỗi không rỗng; trả về chuỗi đã cắt khoảng trắng."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} không được để trống")
    return value.strip()


def require_positive_int(value: Any, field_name: str) -> int:
    """Số nguyên dương."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{field_name} phải là số nguyên dương")
    return value


def require_non_negative(value: Any, field_name: str) -> float:
    """Số không âm (int hoặc float)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValidationError(f"{field_name} phải là số không âm")
    return value


def require_date(value: Any, field_name: str) -> date:
    """Giá trị kiểu ngày."""
    if isinstance(value, datetime):
        return value.date()
    if not isinstance(value, date):
        raise ValidationError(f"{field_name} phải là ngày hợp lệ")
    return value


def optional_date(value: Any, field_name: str) -> Optional[date]:
    """Ngày hoặc None."""
    if value is None:
        return None
    return require_date(value, field_name)


def parse_iso_date(text: Any, field_name: str) -> date:
    """Đọc ngày dạng YYYY-MM-DD."""
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} không đúng định dạng YYYY-MM-DD: {text!r}") from exc


def parse_optional_iso_date(text: Any, field_name: str) -> Optional[date]:
    """Đọc ngày dạng YYYY-MM-DD, cho phép rỗng/None."""
    if text in (None, ""):
        return None
    return parse_iso_date(text, field_name)


def iso_or_none(value: Optional[date]) -> Optional[str]:
    """Chuyển ngày thành chuỗi ISO (hoặc None)."""
    return value.isoformat() if value else None


def parse_enum(enum_cls: Type[E], value: Any, field_name: str) -> E:
    """Chuyển giá trị thành thành viên của enum, báo lỗi dễ hiểu nếu sai."""
    try:
        return enum_cls(value)
    except ValueError as exc:
        raise ValidationError(f"{field_name} không hợp lệ: {value!r}") from exc
