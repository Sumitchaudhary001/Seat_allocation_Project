"""Aggregate metrics for the dashboard."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=schemas.DashboardStats)
def dashboard(db: Session = Depends(get_db)):
    total_employees = db.scalar(select(func.count(models.Employee.id))) or 0
    active_employees = (
        db.scalar(
            select(func.count(models.Employee.id)).where(
                models.Employee.status == "active"
            )
        )
        or 0
    )
    new_joiners = (
        db.scalar(
            select(func.count(models.Employee.id)).where(
                models.Employee.is_new_joiner.is_(True)
            )
        )
        or 0
    )
    new_joiners_without_seat = (
        db.scalar(
            select(func.count(models.Employee.id)).where(
                models.Employee.is_new_joiner.is_(True),
                models.Employee.seat_id.is_(None),
            )
        )
        or 0
    )
    total_projects = db.scalar(select(func.count(models.Project.id))) or 0
    active_projects = (
        db.scalar(
            select(func.count(models.Project.id)).where(
                models.Project.status == "active"
            )
        )
        or 0
    )

    total_seats = db.scalar(select(func.count(models.Seat.id))) or 0
    occupied_seats = (
        db.scalar(
            select(func.count(models.Seat.id)).where(models.Seat.status == "occupied")
        )
        or 0
    )
    available_seats = (
        db.scalar(
            select(func.count(models.Seat.id)).where(models.Seat.status == "available")
        )
        or 0
    )
    reserved_seats = (
        db.scalar(
            select(func.count(models.Seat.id)).where(models.Seat.status == "reserved")
        )
        or 0
    )
    utilization = round(
        (occupied_seats / total_seats * 100) if total_seats else 0.0, 2
    )

    # by building
    by_building_rows = db.execute(
        select(
            models.Building.name,
            func.count(models.Seat.id).label("total"),
            func.sum(
                case((models.Seat.status == "occupied", 1), else_=0)
            ).label("occupied"),
        )
        .join(models.Floor, models.Floor.building_id == models.Building.id)
        .join(models.Seat, models.Seat.floor_id == models.Floor.id)
        .group_by(models.Building.name)
        .order_by(models.Building.name)
    ).all()
    by_building = [
        {
            "building": name,
            "total_seats": total,
            "occupied": int(occ or 0),
            "available": total - int(occ or 0),
            "utilization_pct": round(
                (int(occ or 0) / total * 100) if total else 0.0, 2
            ),
        }
        for name, total, occ in by_building_rows
    ]

    # by department
    by_dept_rows = db.execute(
        select(models.Employee.department, func.count(models.Employee.id))
        .group_by(models.Employee.department)
        .order_by(func.count(models.Employee.id).desc())
    ).all()
    by_department = [
        {"department": d, "employee_count": c} for d, c in by_dept_rows
    ]

    # top projects by headcount
    top_project_rows = db.execute(
        select(
            models.Project.code,
            models.Project.name,
            func.count(models.Employee.id).label("headcount"),
        )
        .join(models.Employee, models.Employee.project_id == models.Project.id)
        .group_by(models.Project.id)
        .order_by(func.count(models.Employee.id).desc())
        .limit(10)
    ).all()
    top_projects = [
        {"code": c, "name": n, "headcount": h} for c, n, h in top_project_rows
    ]

    return schemas.DashboardStats(
        total_employees=total_employees,
        active_employees=active_employees,
        new_joiners=new_joiners,
        new_joiners_without_seat=new_joiners_without_seat,
        total_projects=total_projects,
        active_projects=active_projects,
        total_seats=total_seats,
        occupied_seats=occupied_seats,
        available_seats=available_seats,
        reserved_seats=reserved_seats,
        utilization_pct=utilization,
        by_building=by_building,
        by_department=by_department,
        top_projects=top_projects,
    )
