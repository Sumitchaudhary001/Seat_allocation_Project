"""Natural language query endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from .. import ai_parser, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _emp_row(emp: models.Employee) -> dict:
    return {
        "id": emp.id,
        "employee_code": emp.employee_code,
        "name": emp.name,
        "email": emp.email,
        "department": emp.department,
        "role": emp.role,
        "is_new_joiner": emp.is_new_joiner,
        "project_code": emp.project.code if emp.project else None,
        "project_name": emp.project.name if emp.project else None,
        "seat_code": emp.seat.seat_code if emp.seat else None,
        "building": emp.seat.floor.building.name if emp.seat else None,
        "floor": emp.seat.floor.floor_number if emp.seat else None,
    }


def _seat_row(seat: models.Seat) -> dict:
    return {
        "id": seat.id,
        "seat_code": seat.seat_code,
        "status": seat.status,
        "building": seat.floor.building.name,
        "floor": seat.floor.floor_number,
    }


def _project_row(p: models.Project, headcount: int) -> dict:
    return {
        "id": p.id,
        "code": p.code,
        "name": p.name,
        "department": p.department,
        "manager": p.manager_name,
        "status": p.status,
        "headcount": headcount,
    }


@router.post("/query", response_model=schemas.AIQueryResponse)
def ai_query(payload: schemas.AIQueryRequest, db: Session = Depends(get_db)):
    intent = ai_parser.parse(payload.query)
    f = intent.filters
    explanation_parts: list[str] = [f"Interpreted as a {intent.entity} query"]

    # ---------------- EMPLOYEES ----------------
    if intent.entity == "employees":
        stmt = select(models.Employee).options(
            joinedload(models.Employee.project),
            joinedload(models.Employee.seat)
            .joinedload(models.Seat.floor)
            .joinedload(models.Floor.building),
        )
        count_stmt = select(func.count(models.Employee.id))

        need_seat_join = "building" in f or "floor_number" in f
        need_project_join = "project_code" in f

        if need_seat_join:
            stmt = stmt.join(models.Employee.seat).join(models.Seat.floor).join(models.Floor.building)
            count_stmt = (
                count_stmt.join(models.Seat, models.Employee.seat_id == models.Seat.id)
                .join(models.Floor, models.Seat.floor_id == models.Floor.id)
                .join(models.Building, models.Floor.building_id == models.Building.id)
            )
        if need_project_join:
            stmt = stmt.join(models.Employee.project)
            count_stmt = count_stmt.join(
                models.Project, models.Employee.project_id == models.Project.id
            )

        conds = []
        if f.get("is_new_joiner") is not None:
            conds.append(models.Employee.is_new_joiner.is_(bool(f["is_new_joiner"])))
        if f.get("has_seat") is True:
            conds.append(models.Employee.seat_id.is_not(None))
        elif f.get("has_seat") is False:
            conds.append(models.Employee.seat_id.is_(None))
        if f.get("department"):
            conds.append(models.Employee.department == f["department"])
        if f.get("employee_status"):
            conds.append(models.Employee.status == f["employee_status"])
        if f.get("project_code"):
            conds.append(models.Project.code == f["project_code"])
        if f.get("building"):
            conds.append(models.Building.name == f["building"])
        if f.get("floor_number") is not None:
            conds.append(models.Floor.floor_number == f["floor_number"])
        if f.get("q"):
            conds.append(models.Employee.name.ilike(f"%{f['q']}%"))

        for c in conds:
            stmt = stmt.where(c)
            count_stmt = count_stmt.where(c)

        total = db.scalar(count_stmt) or 0
        explanation_parts.append(f"with filters {f}")

        if intent.aggregate == "count":
            return schemas.AIQueryResponse(
                query=payload.query,
                interpreted={"entity": "employees", "aggregate": "count", "filters": f},
                result_type="stat",
                count=total,
                data={"count": total},
                explanation="; ".join(explanation_parts),
            )

        rows = db.scalars(stmt.order_by(models.Employee.id).limit(50)).unique().all()
        return schemas.AIQueryResponse(
            query=payload.query,
            interpreted={"entity": "employees", "aggregate": "list", "filters": f},
            result_type="employees",
            count=total,
            data=[_emp_row(e) for e in rows],
            explanation="; ".join(explanation_parts) + f"; returning first {len(rows)} of {total}",
        )

    # ---------------- SEATS ----------------
    if intent.entity == "seats":
        stmt = (
            select(models.Seat)
            .options(joinedload(models.Seat.floor).joinedload(models.Floor.building))
            .join(models.Seat.floor)
            .join(models.Floor.building)
        )
        count_stmt = (
            select(func.count(models.Seat.id))
            .join(models.Floor, models.Seat.floor_id == models.Floor.id)
            .join(models.Building, models.Floor.building_id == models.Building.id)
        )
        conds = []
        if f.get("status"):
            conds.append(models.Seat.status == f["status"])
        if f.get("building"):
            conds.append(models.Building.name == f["building"])
        if f.get("floor_number") is not None:
            conds.append(models.Floor.floor_number == f["floor_number"])
        for c in conds:
            stmt = stmt.where(c)
            count_stmt = count_stmt.where(c)

        total = db.scalar(count_stmt) or 0
        if intent.aggregate == "count":
            return schemas.AIQueryResponse(
                query=payload.query,
                interpreted={"entity": "seats", "aggregate": "count", "filters": f},
                result_type="stat",
                count=total,
                data={"count": total},
                explanation=f"Counted seats with filters {f}",
            )

        rows = db.scalars(stmt.order_by(models.Seat.id).limit(50)).unique().all()
        return schemas.AIQueryResponse(
            query=payload.query,
            interpreted={"entity": "seats", "aggregate": "list", "filters": f},
            result_type="seats",
            count=total,
            data=[_seat_row(s) for s in rows],
            explanation=f"Listed seats with filters {f}; first {len(rows)} of {total}",
        )

    # ---------------- PROJECTS ----------------
    stmt = (
        select(models.Project, func.count(models.Employee.id))
        .outerjoin(models.Employee, models.Employee.project_id == models.Project.id)
        .group_by(models.Project.id)
        .order_by(func.count(models.Employee.id).desc())
    )
    count_stmt = select(func.count(models.Project.id))
    if f.get("department"):
        stmt = stmt.where(models.Project.department == f["department"])
        count_stmt = count_stmt.where(models.Project.department == f["department"])
    if f.get("project_status"):
        stmt = stmt.where(models.Project.status == f["project_status"])
        count_stmt = count_stmt.where(models.Project.status == f["project_status"])

    total = db.scalar(count_stmt) or 0
    if intent.aggregate == "count":
        return schemas.AIQueryResponse(
            query=payload.query,
            interpreted={"entity": "projects", "aggregate": "count", "filters": f},
            result_type="stat",
            count=total,
            data={"count": total},
            explanation=f"Counted projects with filters {f}",
        )
    rows = db.execute(stmt.limit(50)).all()
    return schemas.AIQueryResponse(
        query=payload.query,
        interpreted={"entity": "projects", "aggregate": "list", "filters": f},
        result_type="projects",
        count=total,
        data=[_project_row(p, h) for p, h in rows],
        explanation=f"Listed projects with filters {f}",
    )


@router.get("/examples")
def examples() -> dict:
    return {
        "examples": [
            "How many new joiners don't have a seat?",
            "Show employees in project P001",
            "List available seats on floor 3",
            "How many seats are in Building A?",
            "Show engineering employees without a seat",
            "Count occupied seats in Building B",
            "List new joiners in Product department",
            "Show employees on floor 2",
            "How many active projects?",
        ]
    }
