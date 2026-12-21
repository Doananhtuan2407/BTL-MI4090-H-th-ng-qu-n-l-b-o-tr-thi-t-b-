"""Bộ phát sự kiện và các bên quan sát (mẫu Observer)."""
from __future__ import annotations

import logging
from typing import List

from maintenance.application.interfaces import IEventListener
from maintenance.domain.events import DomainEvent

logger = logging.getLogger(__name__)


class EventBus:
    """Nơi các dịch vụ phát sự kiện; các listener đăng ký để nhận."""

    def __init__(self) -> None:
        self._listeners: List[IEventListener] = []

    def subscribe(self, listener: IEventListener) -> None:
        """Đăng ký một listener."""
        self._listeners.append(listener)

    def publish(self, event: DomainEvent) -> None:
        """Gửi sự kiện tới mọi listener; lỗi của một listener không làm hỏng luồng chính."""
        for listener in self._listeners:
            try:
                listener.on_event(event)
            except Exception:  # noqa: BLE001 - cố ý cô lập lỗi của listener
                logger.exception("Listener %s gặp lỗi khi xử lý %s", type(listener).__name__, event.name)


class NotificationCollector(IEventListener):
    """Gom thông báo trong bộ nhớ để giao diện hiển thị (dịch vụ không tự in ra màn hình)."""

    def __init__(self) -> None:
        self._messages: List[str] = []

    def on_event(self, event: DomainEvent) -> None:
        self._messages.append(event.message)

    def pop_all(self) -> List[str]:
        """Lấy và xóa toàn bộ thông báo đang chờ."""
        messages, self._messages = self._messages, []
        return messages


class LoggingListener(IEventListener):
    """Ghi mọi sự kiện vào log."""

    def on_event(self, event: DomainEvent) -> None:
        logger.info("[%s] %s", event.name, event.message)
