"""Seat allocation, release, and new-joiner auto-allocation."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/allocations", tags=["allocations"])


@router.post("/allocate", response_model=schemas.AllocationOut, status_code=201)
def allocate_seat(
    payload: schemas.AllocateSeatRequest, db: Session = Depends(get_db)
):
    employee = crud.get_employee(db, payload.employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")

    if payload.seat_id is not None:
        seat = crud.get_seat(db, payload.seat_id)
        if seat is None:
            raise HTTPException(404, "Seat not found")
        if seat.status != "available":
            raise HTTPException(409, f"Seat is {seat.status}, not available")
    else:
        seat = crud.first_available_seat(db)
        if seat is None:
            raise HTTPException(409, "No seats available")

    return crud.allocate_seat(db, employee, seat)


@router.post("/release/{employee_id}", status_code=200)
def release_seat(employee_id: int, db: Session = Depends(get_db)):
    employee = crud.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    if employee.seat_id is None:
        raise HTTPException(409, "Employee has no seat to release")
    alloc = crud.release_seat(db, employee)
    return {
        "employee_id": employee.id,
        "released_allocation_id": alloc.id if alloc else None,
    }


@router.post("/onboard-new-joiners")
def onboard_new_joiners(limit: int = 100, db: Session = Depends(get_db)):
    """Auto-allocate seats to new joiners who don't have one yet."""
    joiners = (
        db.query(models.Employee)
        .filter(
            models.Employee.is_new_joiner.is_(True),
            models.Employee.seat_id.is_(None),
            models.Employee.status == "active",
        )
        .limit(limit)
        .all()
    )
    allocated = 0
    skipped = 0
    for j in joiners:
        seat = crud.first_available_seat(db)
        if seat is None:
            skipped += 1
            continue
        crud.allocate_seat(db, j, seat)
        allocated += 1
    return {"processed": len(joiners), "allocated": allocated, "skipped": skipped}


@router.get("/history/{employee_id}", response_model=list[schemas.AllocationOut])
def allocation_history(employee_id: int, db: Session = Depends(get_db)):
    employee = crud.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    return (
        db.query(models.Allocation)
        .filter(models.Allocation.employee_id == employee_id)
        .order_by(models.Allocation.allocated_at.desc())
        .all()
    )
