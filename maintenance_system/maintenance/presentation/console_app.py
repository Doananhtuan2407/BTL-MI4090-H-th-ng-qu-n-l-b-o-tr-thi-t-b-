"""Giao diện console. Chỉ nhập/xuất và gọi dịch vụ, không chứa quy tắc nghiệp vụ.

Mỗi hàm ucN_* là "hàm điều khiển" của một Use Case trong báo cáo.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, TypeVar

from maintenance.application.hub import ServiceHub
from maintenance.domain.enums import AssetStatus, OrderStatus, Severity
from maintenance.domain.equipment import EquipmentAsset, FieldSpec
from maintenance.domain.exceptions import BusinessRuleError, MaintenanceError, NotFoundError
from maintenance.domain.work_order import WorkOrder
from maintenance.presentation.console_io import ConsoleIO
from maintenance.presentation.formatters import (
    ASSET_STATUS_LABELS,
    ORDER_STATUS_LABELS,
    ORDER_TYPE_LABELS,
    SEVERITY_LABELS,
    format_date,
    format_money,
)

logger = logging.getLogger(__name__)
Item = TypeVar("Item")
MenuEntry = Tuple[str, str, Callable[[], None]]


class ConsoleApp:
    """Ứng dụng console cho hệ thống quản lý bảo trì thiết bị."""

    def __init__(self, hub: ServiceHub, io: ConsoleIO) -> None:
        self._hub = hub
        self._io = io

    # ======================================================================
    # Vòng lặp chính
    # ======================================================================
    def run(self) -> None:
        io = self._io
        io.say("=" * 64)
        io.say("   HỆ THỐNG QUẢN LÝ BẢO TRÌ THIẾT BỊ")
        io.say("=" * 64)
        try:
            self._show_dashboard()
            self._menu("MENU CHÍNH", [
                ("1", "Quản lý thiết bị", self.uc1_manage_assets),
                ("2", "Lịch bảo trì định kỳ", self.uc2_manage_schedules),
                ("3", "Ghi nhận sự cố", self.uc3_report_breakdown),
                ("4", "Xử lý phiếu công việc", self.uc4_process_work_orders),
                ("5", "Quản lý vật tư phụ tùng", self.uc5_manage_inventory),
                ("6", "Thống kê báo cáo", self.uc6_statistics),
                ("7", "Danh mục bộ phận / kỹ thuật viên", self.manage_catalogs),
            ], exit_label="Thoát")
        except (EOFError, KeyboardInterrupt):
            io.say()
        io.say("Tạm biệt!")

    def _menu(self, title: str, entries: Sequence[MenuEntry], exit_label: str = "Quay lại") -> None:
        """Hiển thị menu và lặp cho đến khi người dùng chọn thoát."""
        options = [(key, label) for key, label, _ in entries] + [("0", exit_label)]
        handlers: Dict[str, Callable[[], None]] = {key: handler for key, _, handler in entries}
        while True:
            self._io.say()
            self._io.say(f"--- {title} ---")
            choice = self._io.ask_choice("Chọn", options)
            if choice == "0":
                return
            self._run_guarded(handlers[choice])

    def _run_guarded(self, action: Callable[[], None]) -> None:
        """Chạy một chức năng, bắt lỗi nghiệp vụ và lỗi bất ngờ để chương trình không bị dừng."""
        try:
            action()
        except MaintenanceError as exc:
            self._io.say(f"[Lỗi] {exc}")
        except (EOFError, KeyboardInterrupt):
            raise
        except Exception:  # noqa: BLE001 - lưới an toàn cuối cùng cho giao diện
            logger.exception("Lỗi không mong đợi")
            self._io.say("[Lỗi hệ thống] Có lỗi không mong đợi, chi tiết được ghi trong file log.")
        finally:
            self._flush_notifications()

    def _flush_notifications(self) -> None:
        for message in self._hub.notifications.pop_all():
            self._io.say(f"  (!) {message}")

    def _show_dashboard(self) -> None:
        hub = self._hub
        open_orders = [o for o in hub.orders.list_orders() if o.is_open]
        self._io.say(
            f"Thiết bị: {len(hub.assets.list_assets())} | Phiếu đang mở: {len(open_orders)} | "
            f"Đến hạn bảo trì: {len(hub.schedules.list_due())} | "
            f"Vật tư tồn thấp: {len(hub.inventory.list_low_stock())}"
        )

    # ======================================================================
    # UC1 - Quản lý thiết bị
    # ======================================================================
    def uc1_manage_assets(self) -> None:
        self._menu("QUẢN LÝ THIẾT BỊ", [
            ("1", "Thêm thiết bị", self._add_asset),
            ("2", "Danh sách thiết bị", self._list_assets),
            ("3", "Tìm kiếm thiết bị", self._search_assets),
            ("4", "Cập nhật tên / bộ phận", self._update_asset),
            ("5", "Đổi trạng thái", self._change_asset_status),
            ("6", "Xóa thiết bị", self._remove_asset),
        ])

    def _add_asset(self) -> None:
        type_info = self._pick(self._hub.assets.asset_types(), lambda t: t.label, "Loại thiết bị")
        department = self._pick_department()
        name = self._io.ask("Tên thiết bị")
        purchase_date = self._io.ask_date("Ngày mua (dd/mm/yyyy)")
        extra = self._ask_extra_fields(type_info.extra_fields)
        asset = self._hub.assets.add_asset(type_info.code, name, purchase_date, department.id, **extra)
        self._io.say(f"Đã thêm thiết bị {asset.id} - {asset.name}")

    def _ask_extra_fields(self, specs: Sequence[FieldSpec]) -> Dict[str, Any]:
        values: Dict[str, Any] = {}
        for spec in specs:
            default_zero = None if spec.required else 0
            if spec.kind == "int":
                value: Any = self._io.ask_int(spec.label, minimum=0, default=default_zero)
            elif spec.kind == "float":
                value = self._io.ask_float(spec.label, minimum=0, default=default_zero)
            elif spec.kind == "date":
                value = self._io.ask_date(f"{spec.label} (dd/mm/yyyy)", allow_empty=not spec.required)
            else:
                value = self._io.ask(spec.label, allow_empty=not spec.required)
            if value in ("", None):
                continue
            values[spec.key] = value
        return values

    def _list_assets(self) -> None:
        self._print_assets(self._hub.assets.list_assets())

    def _search_assets(self) -> None:
        keyword = self._io.ask("Từ khóa (mã, tên hoặc nhóm)")
        self._print_assets(self._hub.assets.search_assets(keyword))

    def _print_assets(self, assets: Sequence[EquipmentAsset]) -> None:
        if not assets:
            self._io.say("Không có thiết bị nào.")
            return
        departments = {d.id: d.name for d in self._hub.catalog.list_departments()}
        self._io.table(
            ["Mã", "Tên", "Loại", "Bộ phận", "Trạng thái", "Thông tin thêm"],
            [(a.id, a.name, a.LABEL, departments.get(a.department_id, a.department_id),
              ASSET_STATUS_LABELS[a.status], a.describe_extra()) for a in assets],
        )

    def _update_asset(self) -> None:
        asset = self._pick_asset("Chọn thiết bị cần sửa")
        name = self._io.ask("Tên mới", default=asset.name)
        department_id: Optional[str] = None
        if self._io.ask_yes_no("Đổi bộ phận?", default=False):
            department_id = self._pick_department().id
        self._hub.assets.update_asset(asset.id, name=name, department_id=department_id)
        self._io.say("Đã cập nhật.")

    def _change_asset_status(self) -> None:
        asset = self._pick_asset("Chọn thiết bị")
        status = self._pick(list(AssetStatus), lambda s: ASSET_STATUS_LABELS[s], "Trạng thái mới")
        self._hub.assets.change_status(asset.id, status)
        self._io.say(f"Thiết bị {asset.id} chuyển sang '{ASSET_STATUS_LABELS[status]}'.")

    def _remove_asset(self) -> None:
        asset = self._pick_asset("Chọn thiết bị cần xóa")
        if self._io.ask_yes_no(f"Xóa thiết bị {asset.id} - {asset.name}?", default=False):
            self._hub.assets.remove_asset(asset.id)
            self._io.say("Đã xóa.")

    # ======================================================================
    # UC2 - Lịch bảo trì định kỳ
    # ======================================================================
    def uc2_manage_schedules(self) -> None:
        self._menu("LỊCH BẢO TRÌ ĐỊNH KỲ", [
            ("1", "Tạo lịch cho thiết bị", self._create_schedule),
            ("2", "Danh sách lịch", self._list_schedules),
            ("3", "Thiết bị đến hạn bảo trì", self._list_due),
            ("4", "Sinh phiếu bảo trì cho thiết bị đến hạn", self._generate_preventive_orders),
        ])

    def _create_schedule(self) -> None:
        asset = self._pick_asset("Chọn thiết bị")
        default_interval = asset.get_maintenance_interval_days()
        interval = self._io.ask_int("Chu kỳ bảo trì (ngày)", minimum=1, default=default_interval)
        last_done = self._io.ask_date("Ngày bảo trì gần nhất", default=asset.purchase_date)
        schedule = self._hub.schedules.create_schedule(asset.id, interval, last_done)
        self._io.say(f"Đã tạo lịch {schedule.id}, đến hạn {format_date(schedule.next_due_date)}")

    def _list_schedules(self) -> None:
        schedules = self._hub.schedules.list_schedules()
        if not schedules:
            self._io.say("Chưa có lịch bảo trì nào.")
            return
        today = self._hub.schedules.current_date()
        rows = []
        for s in schedules:
            asset = self._hub.assets.get_asset(s.asset_id)
            days = s.days_until_due(today)
            state = f"quá hạn {-days} ngày" if days < 0 else f"còn {days} ngày"
            rows.append((s.id, f"{asset.id} - {asset.name}", s.interval_days,
                         format_date(s.last_done_date), format_date(s.next_due_date), state))
        self._io.table(["Mã lịch", "Thiết bị", "Chu kỳ", "Lần gần nhất", "Đến hạn", "Tình trạng"], rows)

    def _list_due(self) -> None:
        due = self._hub.schedules.list_due()
        if not due:
            self._io.say("Không có thiết bị nào đến hạn bảo trì.")
            return
        rows = [(s.id, s.asset_id, self._hub.assets.get_asset(s.asset_id).name,
                 format_date(s.next_due_date)) for s in due]
        self._io.table(["Mã lịch", "Mã TB", "Tên thiết bị", "Đến hạn"], rows)

    def _generate_preventive_orders(self) -> None:
        created = self._hub.schedules.generate_preventive_orders()
        if not created:
            self._io.say("Không có phiếu mới được tạo (không có thiết bị đến hạn hoặc đã có phiếu mở).")
            return
        self._io.say(f"Đã tạo {len(created)} phiếu bảo trì định kỳ:")
        self._print_orders(created)

    # ======================================================================
    # UC3 - Ghi nhận sự cố
    # ======================================================================
    def uc3_report_breakdown(self) -> None:
        asset = self._pick_asset("Chọn thiết bị gặp sự cố")
        description = self._io.ask("Mô tả sự cố")
        severity = self._pick(list(Severity), lambda s: SEVERITY_LABELS[s], "Mức độ nghiêm trọng")
        report, order = self._hub.breakdowns.report_breakdown(asset.id, description, severity)
        self._io.say(f"Đã ghi nhận sự cố {report.id}, tạo phiếu sửa chữa {order.id}.")
        if self._io.ask_yes_no("Tự động phân công kỹ thuật viên?"):
            try:
                self._hub.orders.auto_assign(order.id)
            except BusinessRuleError as exc:
                self._io.say(f"Chưa phân công được: {exc}")

    # ======================================================================
    # UC4 - Xử lý phiếu công việc
    # ======================================================================
    def uc4_process_work_orders(self) -> None:
        self._menu("XỬ LÝ PHIẾU CÔNG VIỆC", [
            ("1", "Danh sách phiếu", self._list_orders),
            ("2", "Xem chi tiết phiếu", self._show_order_detail),
            ("3", "Phân công thủ công", self._assign_order),
            ("4", "Phân công tự động", self._auto_assign_order),
            ("5", "Bắt đầu xử lý", self._start_order),
            ("6", "Dùng vật tư", self._use_part),
            ("7", "Hoàn thành phiếu", self._complete_order),
            ("8", "Hủy phiếu", self._cancel_order),
        ])

    def _list_orders(self) -> None:
        self._print_orders(self._hub.orders.list_orders())

    def _print_orders(self, orders: Sequence[WorkOrder]) -> None:
        if not orders:
            self._io.say("Không có phiếu nào.")
            return
        technicians = {t.id: t.name for t in self._hub.catalog.list_technicians()}
        rows = [(o.id, o.asset_id, ORDER_TYPE_LABELS[o.order_type], ORDER_STATUS_LABELS[o.status],
                 technicians.get(o.technician_id or "", "-"), format_date(o.created_date),
                 format_money(o.total_cost())) for o in orders]
        self._io.table(["Mã phiếu", "Mã TB", "Loại", "Trạng thái", "Kỹ thuật viên", "Ngày tạo", "Chi phí"], rows)

    def _show_order_detail(self) -> None:
        order = self._pick_order("Chọn phiếu")
        asset = self._hub.assets.get_asset(order.asset_id)
        technician = "-"
        if order.technician_id:
            technician = self._hub.catalog.get_technician(order.technician_id).name
        self._io.say(f"Phiếu {order.id} - {ORDER_TYPE_LABELS[order.order_type]} - {ORDER_STATUS_LABELS[order.status]}")
        self._io.say(f"  Thiết bị     : {asset.id} - {asset.name}")
        self._io.say(f"  Mô tả        : {order.description or '-'}")
        self._io.say(f"  Kỹ thuật viên: {technician}")
        self._io.say(f"  Bắt đầu      : {format_date(order.start_date)}   Hoàn thành: {format_date(order.end_date)}")
        self._io.say(f"  Nhân công    : {format_money(order.labor_cost)}")
        for usage in order.usages:
            part = self._hub.inventory.get_part(usage.part_id)
            self._io.say(f"  Vật tư       : {part.name} x{usage.quantity} = {format_money(usage.cost)}")
        self._io.say(f"  TỔNG CHI PHÍ : {format_money(order.total_cost())}")

    def _assign_order(self) -> None:
        order = self._pick_order("Chọn phiếu cần phân công", [OrderStatus.OPEN])
        technician = self._pick(
            self._hub.catalog.list_technicians(),
            lambda t: f"{t.id} - {t.name} ({t.specialty}, {t.active_order_count}/{t.max_active_orders} phiếu)",
            "Kỹ thuật viên",
        )
        self._hub.orders.assign(order.id, technician.id)
        self._io.say("Đã phân công.")

    def _auto_assign_order(self) -> None:
        order = self._pick_order("Chọn phiếu cần phân công", [OrderStatus.OPEN])
        self._hub.orders.auto_assign(order.id)

    def _start_order(self) -> None:
        order = self._pick_order("Chọn phiếu bắt đầu xử lý", [OrderStatus.ASSIGNED])
        self._hub.orders.start(order.id)
        self._io.say("Phiếu chuyển sang đang xử lý, thiết bị chuyển sang đang bảo trì.")

    def _use_part(self) -> None:
        order = self._pick_order("Chọn phiếu đang xử lý", [OrderStatus.IN_PROGRESS])
        part = self._pick(
            self._hub.inventory.list_parts(),
            lambda p: f"{p.id} - {p.name} (tồn {p.stock_qty}, {format_money(p.unit_price)})",
            "Vật tư",
        )
        quantity = self._io.ask_int("Số lượng", minimum=1)
        self._hub.orders.use_part(order.id, part.id, quantity)
        self._io.say("Đã ghi nhận vật tư sử dụng.")

    def _complete_order(self) -> None:
        order = self._pick_order("Chọn phiếu hoàn thành", [OrderStatus.IN_PROGRESS])
        hours = self._io.ask_float("Số giờ công", minimum=0)
        done = self._hub.orders.complete(order.id, hours)
        self._io.say(f"Tổng chi phí: {format_money(done.total_cost())}")

    def _cancel_order(self) -> None:
        order = self._pick_order("Chọn phiếu cần hủy", [OrderStatus.OPEN, OrderStatus.ASSIGNED])
        if self._io.ask_yes_no(f"Hủy phiếu {order.id}?", default=False):
            self._hub.orders.cancel(order.id)
            self._io.say("Đã hủy phiếu.")

    # ======================================================================
    # UC5 - Vật tư phụ tùng
    # ======================================================================
    def uc5_manage_inventory(self) -> None:
        self._menu("VẬT TƯ PHỤ TÙNG", [
            ("1", "Danh sách vật tư", self._list_parts),
            ("2", "Thêm vật tư mới", self._add_part),
            ("3", "Nhập kho", self._restock_part),
            ("4", "Vật tư tồn thấp", self._list_low_stock),
        ])

    def _print_parts(self, parts: Sequence[Any]) -> None:
        if not parts:
            self._io.say("Không có vật tư nào.")
            return
        self._io.table(
            ["Mã", "Tên vật tư", "Tồn kho", "Đơn giá", "Ngưỡng tối thiểu"],
            [(p.id, p.name, p.stock_qty, format_money(p.unit_price), p.min_stock) for p in parts],
        )

    def _list_parts(self) -> None:
        self._print_parts(self._hub.inventory.list_parts())

    def _add_part(self) -> None:
        name = self._io.ask("Tên vật tư")
        quantity = self._io.ask_int("Số lượng ban đầu", minimum=0)
        price = self._io.ask_float("Đơn giá (đồng)", minimum=0)
        part = self._hub.inventory.add_part(name, quantity, price)
        self._io.say(f"Đã thêm vật tư {part.id} - {part.name}")

    def _restock_part(self) -> None:
        part = self._pick(self._hub.inventory.list_parts(), lambda p: f"{p.id} - {p.name} (tồn {p.stock_qty})", "Vật tư")
        quantity = self._io.ask_int("Số lượng nhập", minimum=1)
        updated = self._hub.inventory.restock(part.id, quantity)
        self._io.say(f"Tồn kho '{updated.name}' hiện là {updated.stock_qty}")

    def _list_low_stock(self) -> None:
        self._print_parts(self._hub.inventory.list_low_stock())

    # ======================================================================
    # UC6 - Thống kê
    # ======================================================================
    def uc6_statistics(self) -> None:
        self._menu("THỐNG KÊ BÁO CÁO", [
            ("1", "Chi phí bảo trì theo thiết bị", self._report_cost_by_asset),
            ("2", "Lịch sử bảo trì của một thiết bị", self._report_asset_history),
            ("3", "Tổng hợp phiếu theo trạng thái", self._report_status_summary),
            ("4", "Thiết bị hỏng nhiều nhất", self._report_top_breakdowns),
        ])

    def _report_cost_by_asset(self) -> None:
        rows = self._hub.reports.completed_cost_by_asset()
        if not rows:
            self._io.say("Chưa có phiếu nào hoàn thành.")
            return
        self._io.table(["Mã TB", "Tên thiết bị", "Số phiếu", "Chi phí"],
                       [(r.asset_id, r.asset_name, r.order_count, format_money(r.total_cost)) for r in rows])
        self._io.say(f"Tổng chi phí bảo trì: {format_money(self._hub.reports.total_maintenance_cost())}")

    def _report_asset_history(self) -> None:
        asset = self._pick_asset("Chọn thiết bị")
        self._print_orders(self._hub.reports.history_of_asset(asset.id))

    def _report_status_summary(self) -> None:
        summary = self._hub.reports.order_status_summary()
        self._io.table(["Trạng thái", "Số phiếu"],
                       [(ORDER_STATUS_LABELS[status], count) for status, count in summary.items()])

    def _report_top_breakdowns(self) -> None:
        rows = self._hub.reports.top_breakdown_assets()
        if not rows:
            self._io.say("Chưa có sự cố nào được ghi nhận.")
            return
        self._io.table(["Mã TB", "Tên thiết bị", "Số lần hỏng"],
                       [(r.asset_id, r.asset_name, r.breakdown_count) for r in rows])

    # ======================================================================
    # Danh mục
    # ======================================================================
    def manage_catalogs(self) -> None:
        self._menu("DANH MỤC", [
            ("1", "Danh sách bộ phận", self._list_departments),
            ("2", "Thêm bộ phận", self._add_department),
            ("3", "Danh sách kỹ thuật viên", self._list_technicians),
            ("4", "Thêm kỹ thuật viên", self._add_technician),
        ])

    def _list_departments(self) -> None:
        departments = self._hub.catalog.list_departments()
        if not departments:
            self._io.say("Chưa có bộ phận nào.")
            return
        self._io.table(["Mã", "Tên bộ phận", "Vị trí"], [(d.id, d.name, d.location) for d in departments])

    def _add_department(self) -> None:
        name = self._io.ask("Tên bộ phận")
        location = self._io.ask("Vị trí", allow_empty=True)
        department = self._hub.catalog.add_department(name, location)
        self._io.say(f"Đã thêm bộ phận {department.id}")

    def _list_technicians(self) -> None:
        technicians = self._hub.catalog.list_technicians()
        if not technicians:
            self._io.say("Chưa có kỹ thuật viên nào.")
            return
        self._io.table(
            ["Mã", "Họ tên", "Chuyên môn", "Phiếu đang xử lý"],
            [(t.id, t.name, t.specialty, f"{t.active_order_count}/{t.max_active_orders}") for t in technicians],
        )

    def _add_technician(self) -> None:
        name = self._io.ask("Họ tên")
        category = self._pick(self._hub.assets.asset_types(), lambda t: f"{t.label} ({t.category})", "Chuyên môn")
        technician = self._hub.catalog.add_technician(name, category.category)
        self._io.say(f"Đã thêm kỹ thuật viên {technician.id}")

    # ======================================================================
    # Hàm hỗ trợ chọn đối tượng
    # ======================================================================
    def _pick(self, items: Sequence[Item], label: Callable[[Item], str], title: str) -> Item:
        """Cho người dùng chọn một phần tử theo số thứ tự."""
        if not items:
            raise NotFoundError(f"Chưa có dữ liệu để chọn ({title})")
        self._io.say(f"{title}:")
        for index, item in enumerate(items, start=1):
            self._io.say(f"  {index}. {label(item)}")
        position = self._io.ask_int("Chọn số", minimum=1, maximum=len(items))
        return items[position - 1]

    def _pick_asset(self, title: str) -> EquipmentAsset:
        return self._pick(
            self._hub.assets.list_assets(),
            lambda a: f"{a.id} - {a.name} [{ASSET_STATUS_LABELS[a.status]}]",
            title,
        )

    def _pick_department(self) -> Any:
        return self._pick(self._hub.catalog.list_departments(), lambda d: f"{d.id} - {d.name}", "Bộ phận")

    def _pick_order(self, title: str, statuses: Optional[List[OrderStatus]] = None) -> WorkOrder:
        orders = [o for o in self._hub.orders.list_orders() if statuses is None or o.status in statuses]
        return self._pick(
            orders,
            lambda o: f"{o.id} - {o.asset_id} [{ORDER_STATUS_LABELS[o.status]}] {o.description[:30]}",
            title,
        )
