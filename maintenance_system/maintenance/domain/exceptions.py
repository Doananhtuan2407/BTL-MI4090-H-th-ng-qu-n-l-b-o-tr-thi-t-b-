"""Các ngoại lệ riêng của hệ thống."""
from __future__ import annotations


class MaintenanceError(Exception):
    """Lớp cha của mọi lỗi do hệ thống chủ động ném ra."""


class ValidationError(MaintenanceError):
    """Dữ liệu đầu vào không hợp lệ."""


class NotFoundError(MaintenanceError):
    """Không tìm thấy đối tượng theo mã."""


class BusinessRuleError(MaintenanceError):
    """Vi phạm quy tắc nghiệp vụ."""


class DuplicateError(BusinessRuleError):
    """Đối tượng đã tồn tại."""


class InsufficientStockError(BusinessRuleError):
    """Tồn kho vật tư không đủ."""


class StorageError(MaintenanceError):
    """Lỗi đọc/ghi dữ liệu lưu trữ."""


class ConfigError(MaintenanceError):
    """Lỗi file cấu hình."""
