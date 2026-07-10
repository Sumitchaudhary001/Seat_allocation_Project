"""Seat inventory and search endpoints."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/seats", tags=["seats"])


@router.get("", response_model=list[schemas.SeatOut])
def list_seats(
    building_id: Optional[int] = None,
    floor_id: Optional[int] = None,
    floor_number: Optional[int] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    stmt = (
        select(models.Seat)
        .options(
            joinedload(models.Seat.floor).joinedload(models.Floor.building)
        )
        .order_by(models.Seat.id)
    )
    if building_id is not None or floor_number is not None:
        stmt = stmt.join(models.Seat.floor)
        if building_id is not None:
            stmt = stmt.where(models.Floor.building_id == building_id)
        if floor_number is not None:
            stmt = stmt.where(models.Floor.floor_number == floor_number)
    if floor_id is not None:
        stmt = stmt.where(models.Seat.floor_id == floor_id)
    if status:
        stmt = stmt.where(models.Seat.status == status)
    if q:
        stmt = stmt.where(models.Seat.seat_code.ilike(f"%{q}%"))
    stmt = stmt.limit(limit)
    return db.scalars(stmt).unique().all()


@router.get("/summary")
def seat_summary(db: Session = Depends(get_db)):
    stmt = (
        select(
            models.Building.name.label("building"),
            models.Floor.floor_number.label("floor"),
            models.Seat.status,
            func.count(models.Seat.id),
        )
        .join(models.Floor, models.Seat.floor_id == models.Floor.id)
        .join(models.Building, models.Floor.building_id == models.Building.id)
        .group_by(models.Building.name, models.Floor.floor_number, models.Seat.status)
        .order_by(models.Building.name, models.Floor.floor_number)
    )
    rows = db.execute(stmt).all()
    return [
        {"building": b, "floor": f, "status": s, "count": c} for b, f, s, c in rows
    ]


@router.get("/buildings", response_model=list[schemas.BuildingOut])
def list_buildings(db: Session = Depends(get_db)):
    return db.scalars(select(models.Building).order_by(models.Building.name)).all()


@router.get("/{seat_id}", response_model=schemas.SeatOut)
def get_seat(seat_id: int, db: Session = Depends(get_db)):
    stmt = (
        select(models.Seat)
        .options(
            joinedload(models.Seat.floor).joinedload(models.Floor.building)
        )
        .where(models.Seat.id == seat_id)
    )
    seat = db.scalars(stmt).first()
    if seat is None:
        raise HTTPException(404, "Seat not found")
    return seat
