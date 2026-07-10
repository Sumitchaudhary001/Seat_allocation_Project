"""Reusable CRUD helpers."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from . import models


# ----- lookups -----
def get_employee(db: Session, employee_id: int) -> Optional[models.Employee]:
    return db.get(models.Employee, employee_id)


def get_seat(db: Session, seat_id: int) -> Optional[models.Seat]:
    return db.get(models.Seat, seat_id)


def get_project(db: Session, project_id: int) -> Optional[models.Project]:
    return db.get(models.Project, project_id)


def first_available_seat(db: Session) -> Optional[models.Seat]:
    stmt = (
        select(models.Seat)
        .where(models.Seat.status == "available")
        .order_by(models.Seat.id)
        .limit(1)
    )
    return db.scalars(stmt).first()


def first_available_seat_on_floor(
    db: Session, floor_id: int
) -> Optional[models.Seat]:
    stmt = (
        select(models.Seat)
        .where(models.Seat.status == "available", models.Seat.floor_id == floor_id)
        .order_by(models.Seat.id)
        .limit(1)
    )
    return db.scalars(stmt).first()


# ----- allocation logic -----
def allocate_seat(
    db: Session, employee: models.Employee, seat: models.Seat
) -> models.Allocation:
    """Allocate `seat` to `employee`. Assumes both validated by caller."""
    # end current allocation if any
    if employee.seat_id is not None and employee.seat_id != seat.id:
        release_seat(db, employee, commit=False)

    seat.status = "occupied"
    employee.seat_id = seat.id
    allocation = models.Allocation(employee_id=employee.id, seat_id=seat.id)
    db.add(allocation)
    db.commit()
    db.refresh(allocation)
    return allocation


def release_seat(
    db: Session, employee: models.Employee, commit: bool = True
) -> Optional[models.Allocation]:
    """Release the employee's current seat, closing the open allocation row."""
    if employee.seat_id is None:
        return None
    seat = db.get(models.Seat, employee.seat_id)
    if seat is not None:
        seat.status = "available"

    open_alloc = (
        db.query(models.Allocation)
        .filter(
            models.Allocation.employee_id == employee.id,
            models.Allocation.seat_id == employee.seat_id,
            models.Allocation.released_at.is_(None),
        )
        .order_by(models.Allocation.allocated_at.desc())
        .first()
    )
    if open_alloc is not None:
        open_alloc.released_at = datetime.now(timezone.utc)

    employee.seat_id = None
    if commit:
        db.commit()
        if open_alloc is not None:
            db.refresh(open_alloc)
    return open_alloc


def employee_with_relations(db: Session, employee_id: int) -> Optional[models.Employee]:
    stmt = (
        select(models.Employee)
        .options(
            joinedload(models.Employee.project),
            joinedload(models.Employee.seat)
            .joinedload(models.Seat.floor)
            .joinedload(models.Floor.building),
        )
        .where(models.Employee.id == employee_id)
    )
    return db.scalars(stmt).first()
