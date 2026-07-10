"""Project endpoints."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _to_out(project: models.Project, employee_count: int) -> schemas.ProjectOut:
    return schemas.ProjectOut(
        id=project.id,
        code=project.code,
        name=project.name,
        department=project.department,
        manager_name=project.manager_name,
        start_date=project.start_date,
        end_date=project.end_date,
        status=project.status,
        employee_count=employee_count,
    )


@router.get("", response_model=list[schemas.ProjectOut])
def list_projects(
    q: Optional[str] = Query(None, description="Search by name or code"),
    status: Optional[str] = None,
    department: Optional[str] = None,
    db: Session = Depends(get_db),
):
    stmt = (
        select(
            models.Project, func.count(models.Employee.id).label("emp_count")
        )
        .outerjoin(
            models.Employee, models.Employee.project_id == models.Project.id
        )
        .group_by(models.Project.id)
        .order_by(models.Project.code)
    )
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            (models.Project.name.ilike(like)) | (models.Project.code.ilike(like))
        )
    if status:
        stmt = stmt.where(models.Project.status == status)
    if department:
        stmt = stmt.where(models.Project.department == department)

    rows = db.execute(stmt).all()
    return [_to_out(p, ec) for p, ec in rows]


@router.get("/{project_id}", response_model=schemas.ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    ec = (
        db.query(func.count(models.Employee.id))
        .filter(models.Employee.project_id == project_id)
        .scalar()
        or 0
    )
    return _to_out(project, ec)


@router.post("", response_model=schemas.ProjectOut, status_code=201)
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    if db.query(models.Project).filter(models.Project.code == payload.code).first():
        raise HTTPException(409, "project code already exists")
    project = models.Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return _to_out(project, 0)


@router.patch("/{project_id}", response_model=schemas.ProjectOut)
def update_project(
    project_id: int,
    payload: schemas.ProjectUpdate,
    db: Session = Depends(get_db),
):
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(project, k, v)
    db.commit()
    db.refresh(project)
    ec = (
        db.query(func.count(models.Employee.id))
        .filter(models.Employee.project_id == project_id)
        .scalar()
        or 0
    )
    return _to_out(project, ec)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    # Detach employees before deleting
    db.query(models.Employee).filter(
        models.Employee.project_id == project_id
    ).update({models.Employee.project_id: None})
    db.delete(project)
    db.commit()
    return None
