"""Pydantic schemas for request/response bodies."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Building / Floor ----------
class BuildingOut(ORMModel):
    id: int
    name: str
    city: str


class FloorOut(ORMModel):
    id: int
    floor_number: int
    building_id: int
    building: BuildingOut


# ---------- Seat ----------
class SeatBase(BaseModel):
    seat_code: str
    status: str = "available"


class SeatOut(ORMModel):
    id: int
    seat_code: str
    status: str
    floor: FloorOut


class SeatSummary(ORMModel):
    id: int
    seat_code: str
    status: str


# ---------- Project ----------
class ProjectBase(BaseModel):
    code: str
    name: str
    department: str
    manager_name: str
    start_date: date
    end_date: Optional[date] = None
    status: str = "active"


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[str] = None
    manager_name: Optional[str] = None
    end_date: Optional[date] = None
    status: Optional[str] = None


class ProjectOut(ORMModel, ProjectBase):
    id: int
    employee_count: int = 0


# ---------- Employee ----------
class EmployeeBase(BaseModel):
    employee_code: str
    name: str
    email: EmailStr
    department: str
    role: str
    join_date: date
    is_new_joiner: bool = False
    status: str = "active"
    project_id: Optional[int] = None


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    role: Optional[str] = None
    is_new_joiner: Optional[bool] = None
    status: Optional[str] = None
    project_id: Optional[int] = None


class EmployeeOut(ORMModel, EmployeeBase):
    id: int
    seat: Optional[SeatOut] = None
    project: Optional[ProjectOut] = None


class EmployeeListItem(ORMModel):
    id: int
    employee_code: str
    name: str
    email: str
    department: str
    role: str
    is_new_joiner: bool
    status: str
    project_code: Optional[str] = None
    project_name: Optional[str] = None
    seat_code: Optional[str] = None
    building_name: Optional[str] = None
    floor_number: Optional[int] = None


class PaginatedEmployees(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[EmployeeListItem]


# ---------- Allocation ----------
class AllocateSeatRequest(BaseModel):
    employee_id: int
    seat_id: Optional[int] = Field(
        default=None,
        description="If omitted, the API auto-picks the first available seat.",
    )


class AllocationOut(ORMModel):
    id: int
    employee_id: int
    seat_id: int
    allocated_at: datetime
    released_at: Optional[datetime] = None


# ---------- Dashboard ----------
class DashboardStats(BaseModel):
    total_employees: int
    active_employees: int
    new_joiners: int
    new_joiners_without_seat: int
    total_projects: int
    active_projects: int
    total_seats: int
    occupied_seats: int
    available_seats: int
    reserved_seats: int
    utilization_pct: float
    by_building: list[dict]
    by_department: list[dict]
    top_projects: list[dict]


# ---------- AI Query ----------
class AIQueryRequest(BaseModel):
    query: str


class AIQueryResponse(BaseModel):
    query: str
    interpreted: dict
    result_type: str  # employees | seats | projects | stat | error
    count: int
    data: list[dict] | dict
    explanation: str
