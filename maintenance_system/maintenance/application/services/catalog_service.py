"""Dịch vụ danh mục: bộ phận và kỹ thuật viên."""
from __future__ import annotations

from typing import List, Optional

from maintenance.application.ids import generate_id
from maintenance.application.interfaces import IRepository
from maintenance.domain.department import Department
from maintenance.domain.technician import Technician


class CatalogService:
    """Quản lý dữ liệu danh mục (bộ phận, kỹ thuật viên)."""

    def __init__(
        self,
        department_repo: IRepository[Department],
        technician_repo: IRepository[Technician],
        default_max_orders: int = 3,
    ) -> None:
        self._departments = department_repo
        self._technicians = technician_repo
        self._default_max_orders = default_max_orders

    def add_department(self, name: str, location: str = "") -> Department:
        department = Department(generate_id("DEP", self._ids(self._departments)), name, location)
        self._departments.add(department)
        return department

    def list_departments(self) -> List[Department]:
        return self._departments.get_all()

    def get_department(self, department_id: str) -> Department:
        return self._departments.get(department_id)

    def add_technician(self, name: str, specialty: str, max_active_orders: Optional[int] = None) -> Technician:
        technician = Technician(
            generate_id("TECH", self._ids(self._technicians)),
            name,
            specialty,
            max_active_orders or self._default_max_orders,
        )
        self._technicians.add(technician)
        return technician

    def list_technicians(self) -> List[Technician]:
        return self._technicians.get_all()

    def get_technician(self, technician_id: str) -> Technician:
        return self._technicians.get(technician_id)

    @staticmethod
    def _ids(repo: IRepository) -> List[str]:
        return [item.id for item in repo.get_all()]
