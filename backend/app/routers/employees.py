"""Employee endpoints: list/search/create/update/delete."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from .. import crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/employees", tags=["employees"])


def _to_list_item(emp: models.Employee) -> schemas.EmployeeListItem:
    return schemas.EmployeeListItem(
        id=emp.id,
        employee_code=emp.employee_code,
        name=emp.name,
        email=emp.email,
        department=emp.department,
        role=emp.role,
        is_new_joiner=emp.is_new_joiner,
        status=emp.status,
        project_code=emp.project.code if emp.project else None,
        project_name=emp.project.name if emp.project else None,
        seat_code=emp.seat.seat_code if emp.seat else None,
        building_name=emp.seat.floor.building.name if emp.seat else None,
        floor_number=emp.seat.floor.floor_number if emp.seat else None,
    )


@router.get("", response_model=schemas.PaginatedEmployees)
def list_employees(
    q: Optional[str] = Query(None, description="Search by name, email, or code"),
    department: Optional[str] = None,
    project_id: Optional[int] = None,
    project_code: Optional[str] = None,
    building_id: Optional[int] = None,
    floor_number: Optional[int] = None,
    has_seat: Optional[bool] = Query(
        None, description="true = only allocated, false = only unallocated"
    ),
    is_new_joiner: Optional[bool] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = (
        select(models.Employee)
        .options(
            joinedload(models.Employee.project),
            joinedload(models.Employee.seat)
            .joinedload(models.Seat.floor)
            .joinedload(models.Floor.building),
        )
        .order_by(models.Employee.id)
    )
    count_stmt = select(func.count(models.Employee.id))

    filters = []
    if q:
        like = f"%{q}%"
        filters.append(
            or_(
                models.Employee.name.ilike(like),
                models.Employee.email.ilike(like),
                models.Employee.employee_code.ilike(like),
            )
        )
    if department:
        filters.append(models.Employee.department == department)
    if project_id is not None:
        filters.append(models.Employee.project_id == project_id)
    if project_code:
        stmt = stmt.join(models.Employee.project)
        count_stmt = count_stmt.join(models.Project, models.Employee.project_id == models.Project.id)
        filters.append(models.Project.code == project_code)
    if is_new_joiner is not None:
        filters.append(models.Employee.is_new_joiner == is_new_joiner)
    if status:
        filters.append(models.Employee.status == status)
    if has_seat is True:
        filters.append(models.Employee.seat_id.is_not(None))
    elif has_seat is False:
        filters.append(models.Employee.seat_id.is_(None))
    if building_id is not None or floor_number is not None:
        stmt = stmt.join(models.Employee.seat).join(models.Seat.floor)
        count_stmt = count_stmt.join(
            models.Seat, models.Employee.seat_id == models.Seat.id
        ).join(models.Floor, models.Seat.floor_id == models.Floor.id)
        if building_id is not None:
            filters.append(models.Floor.building_id == building_id)
        if floor_number is not None:
            filters.append(models.Floor.floor_number == floor_number)

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total = db.scalar(count_stmt) or 0
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = db.scalars(stmt).unique().all()

    return schemas.PaginatedEmployees(
        total=total,
        page=page,
        page_size=page_size,
        items=[_to_list_item(e) for e in rows],
    )


@router.get("/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    emp = crud.employee_with_relations(db, employee_id)
    if emp is None:
        raise HTTPException(404, "Employee not found")
    return emp


@router.post("", response_model=schemas.EmployeeOut, status_code=201)
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    exists = (
        db.query(models.Employee)
        .filter(
            or_(
                models.Employee.employee_code == payload.employee_code,
                models.Employee.email == payload.email,
            )
        )
        .first()
    )
    if exists:
        raise HTTPException(409, "employee_code or email already exists")
    emp = models.Employee(**payload.model_dump())
    db.add(emp)
    db.commit()
    return crud.employee_with_relations(db, emp.id)


@router.patch("/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(
    employee_id: int,
    payload: schemas.EmployeeUpdate,
    db: Session = Depends(get_db),
):
    emp = crud.get_employee(db, employee_id)
    if emp is None:
        raise HTTPException(404, "Employee not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(emp, k, v)
    db.commit()
    return crud.employee_with_relations(db, emp.id)


@router.delete("/{employee_id}", status_code=204)
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    emp = crud.get_employee(db, employee_id)
    if emp is None:
        raise HTTPException(404, "Employee not found")
    if emp.seat_id is not None:
        crud.release_seat(db, emp, commit=False)
    db.delete(emp)
    db.commit()
    return None
