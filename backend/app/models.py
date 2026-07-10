"""ORM models for Ethara Seat Allocation."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Building(Base):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    city: Mapped[str] = mapped_column(String(64), nullable=False)

    floors: Mapped[list["Floor"]] = relationship(
        back_populates="building", cascade="all, delete-orphan"
    )


class Floor(Base):
    __tablename__ = "floors"
    __table_args__ = (UniqueConstraint("building_id", "floor_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id"), nullable=False)
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)

    building: Mapped[Building] = relationship(back_populates="floors")
    seats: Mapped[list["Seat"]] = relationship(
        back_populates="floor", cascade="all, delete-orphan"
    )


class Seat(Base):
    __tablename__ = "seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    floor_id: Mapped[int] = mapped_column(ForeignKey("floors.id"), nullable=False)
    seat_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    # available | occupied | reserved | maintenance
    status: Mapped[str] = mapped_column(String(16), default="available", nullable=False)

    floor: Mapped[Floor] = relationship(back_populates="seats")
    employee: Mapped[Optional["Employee"]] = relationship(
        back_populates="seat", uselist=False
    )
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="seat")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    department: Mapped[str] = mapped_column(String(64), nullable=False)
    manager_name: Mapped[str] = mapped_column(String(128), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    # active | on_hold | completed
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)

    employees: Mapped[list["Employee"]] = relationship(back_populates="project")


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    department: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    join_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_new_joiner: Mapped[bool] = mapped_column(default=False, nullable=False)
    # active | inactive | on_leave
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)

    project_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("projects.id"), nullable=True
    )
    seat_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("seats.id"), unique=True, nullable=True
    )

    project: Mapped[Optional[Project]] = relationship(back_populates="employees")
    seat: Mapped[Optional[Seat]] = relationship(back_populates="employee")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="employee")


class Allocation(Base):
    """Full history of seat allocations for auditing."""

    __tablename__ = "allocations"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id"), nullable=False
    )
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id"), nullable=False)
    allocated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    released_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    employee: Mapped[Employee] = relationship(back_populates="allocations")
    seat: Mapped[Seat] = relationship(back_populates="allocations")
