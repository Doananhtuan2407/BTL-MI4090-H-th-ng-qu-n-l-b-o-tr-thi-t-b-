"""Nhập/xuất trên console. Chỉ lớp này được gọi input()/print(), nhờ vậy dễ kiểm thử."""
from __future__ import annotations

from datetime import date, datetime
from typing import Callable, Optional, Sequence, Tuple


class ConsoleIO:
    """Bao bọc input/print để giao diện không phụ thuộc trực tiếp vào console thật."""

    DATE_FORMATS = ("%d/%m/%Y", "%Y-%m-%d")

    def __init__(
        self,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self._input = input_fn
        self._output = output_fn

    def say(self, text: str = "") -> None:
        self._output(text)

    def ask(self, prompt: str, default: Optional[str] = None, allow_empty: bool = False) -> str:
        """Hỏi một chuỗi; lặp lại cho đến khi hợp lệ."""
        suffix = f" [{default}]" if default is not None else ""
        while True:
            raw = self._input(f"{prompt}{suffix}: ").strip()
            if raw:
                return raw
            if default is not None:
                return str(default)
            if allow_empty:
                return ""
            self.say("  Giá trị không được để trống.")

    def ask_int(self, prompt: str, minimum: Optional[int] = None, maximum: Optional[int] = None,
                default: Optional[int] = None) -> int:
        while True:
            raw = self.ask(prompt, None if default is None else str(default))
            try:
                value = int(raw)
            except ValueError:
                self.say("  Vui lòng nhập một số nguyên.")
                continue
            if minimum is not None and value < minimum:
                self.say(f"  Giá trị phải >= {minimum}.")
            elif maximum is not None and value > maximum:
                self.say(f"  Giá trị phải <= {maximum}.")
            else:
                return value

    def ask_float(self, prompt: str, minimum: Optional[float] = None, default: Optional[float] = None) -> float:
        while True:
            raw = self.ask(prompt, None if default is None else f"{default:g}")
            try:
                value = float(raw.replace(",", "."))
            except ValueError:
                self.say("  Vui lòng nhập một số.")
                continue
            if minimum is not None and value < minimum:
                self.say(f"  Giá trị phải >= {minimum:g}.")
            else:
                return value

    def ask_date(self, prompt: str, default: Optional[date] = None, allow_empty: bool = False) -> Optional[date]:
        """Hỏi ngày (dd/mm/yyyy hoặc yyyy-mm-dd)."""
        default_text = default.strftime("%d/%m/%Y") if default else None
        while True:
            raw = self.ask(prompt, default_text, allow_empty=allow_empty)
            if raw == "":
                return None
            parsed = self._parse_date(raw)
            if parsed is not None:
                return parsed
            self.say("  Ngày không hợp lệ, hãy nhập dạng dd/mm/yyyy.")

    def ask_choice(self, prompt: str, options: Sequence[Tuple[str, str]]) -> str:
        """Hiển thị danh sách lựa chọn (khóa, nhãn) và trả về khóa được chọn."""
        valid = {key for key, _ in options}
        for key, label in options:
            self.say(f"  {key}. {label}")
        while True:
            raw = self._input(f"{prompt}: ").strip()
            if raw in valid:
                return raw
            self.say("  Lựa chọn không hợp lệ.")

    def ask_yes_no(self, prompt: str, default: bool = True) -> bool:
        hint = "Y/n" if default else "y/N"
        while True:
            raw = self._input(f"{prompt} ({hint}): ").strip().lower()
            if not raw:
                return default
            if raw in ("y", "yes", "c", "co", "có"):
                return True
            if raw in ("n", "no", "k", "khong", "không"):
                return False
            self.say("  Vui lòng trả lời y hoặc n.")

    def table(self, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
        """In bảng căn cột đơn giản."""
        text_rows = [[str(cell) for cell in row] for row in rows]
        widths = [len(h) for h in headers]
        for row in text_rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))
        line = "  ".join("-" * w for w in widths)
        self.say("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
        self.say(line)
        for row in text_rows:
            self.say("  ".join(c.ljust(w) for c, w in zip(row, widths)))

    @classmethod
    def _parse_date(cls, raw: str) -> Optional[date]:
        for fmt in cls.DATE_FORMATS:
            try:
                return datetime.strptime(raw, fmt).date()
            except ValueError:
                continue
        return None
