"""Seed the database with realistic demo data.

Run: python -m app.seed  (from the backend/ directory)

Generates:
- 10 buildings, 5 floors each, 100 seats per floor  -> 5,000 seats
- 40 projects
- 5,000 employees (200 of them flagged is_new_joiner)
- Allocates ~4,000 seats (leaves ~1,000 unallocated incl. new joiners)
"""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone

from faker import Faker
from sqlalchemy import delete

from .database import Base, SessionLocal, engine
from .models import Allocation, Building, Employee, Floor, Project, Seat

DEPARTMENTS = [
    "Engineering",
    "Product",
    "Design",
    "Marketing",
    "Sales",
    "HR",
    "Finance",
    "Operations",
    "Support",
    "Data",
]

ROLES = [
    "Software Engineer",
    "Senior Software Engineer",
    "Engineering Manager",
    "Product Manager",
    "Designer",
    "Data Analyst",
    "Data Scientist",
    "HR Business Partner",
    "Recruiter",
    "Finance Analyst",
    "Sales Executive",
    "Marketing Manager",
    "Support Specialist",
    "Operations Lead",
]

BUILDING_CITIES = [
    ("A", "Gurugram"),
    ("B", "Gurugram"),
    ("C", "Bengaluru"),
    ("D", "Bengaluru"),
    ("E", "Hyderabad"),
    ("F", "Hyderabad"),
    ("G", "Pune"),
    ("H", "Pune"),
    ("I", "Chennai"),
    ("J", "Noida"),
]

FLOORS_PER_BUILDING = 5
SEATS_PER_FLOOR = 100
NUM_PROJECTS = 40
NUM_EMPLOYEES = 5000
NUM_NEW_JOINERS = 200
NUM_ALLOCATED = 4000  # leaves ~1000 unallocated

RNG_SEED = 42


def reset(db) -> None:
    """Wipe all rows in dependency order."""
    for tbl in (Allocation, Employee, Seat, Floor, Building, Project):
        db.execute(delete(tbl))
    db.commit()


def build_infrastructure(db) -> list[Seat]:
    seats: list[Seat] = []
    for bname, city in BUILDING_CITIES:
        b = Building(name=f"Building {bname}", city=city)
        db.add(b)
        db.flush()
        for fnum in range(1, FLOORS_PER_BUILDING + 1):
            fl = Floor(building_id=b.id, floor_number=fnum)
            db.add(fl)
            db.flush()
            for s in range(1, SEATS_PER_FLOOR + 1):
                seat_code = f"{bname}-{fnum:02d}-{s:03d}"
                seat = Seat(floor_id=fl.id, seat_code=seat_code, status="available")
                db.add(seat)
                seats.append(seat)
    db.commit()
    for s in seats:
        db.refresh(s)
    return seats


def build_projects(db, fake: Faker) -> list[Project]:
    projects: list[Project] = []
    for i in range(1, NUM_PROJECTS + 1):
        start = fake.date_between(start_date="-3y", end_date="today")
        end = None
        status = "active"
        r = random.random()
        if r < 0.15:
            status = "completed"
            end = start + timedelta(days=random.randint(90, 900))
        elif r < 0.25:
            status = "on_hold"
        p = Project(
            code=f"P{i:03d}",
            name=f"{fake.catch_phrase()}",
            department=random.choice(DEPARTMENTS),
            manager_name=fake.name(),
            start_date=start,
            end_date=end,
            status=status,
        )
        db.add(p)
        projects.append(p)
    db.commit()
    for p in projects:
        db.refresh(p)
    return projects


def build_employees(db, projects: list[Project], fake: Faker) -> list[Employee]:
    active_projects = [p for p in projects if p.status != "completed"]
    employees: list[Employee] = []

    # 200 new joiners at the end (recent join_date)
    new_joiner_ids = set(range(NUM_EMPLOYEES - NUM_NEW_JOINERS + 1, NUM_EMPLOYEES + 1))

    for i in range(1, NUM_EMPLOYEES + 1):
        is_new = i in new_joiner_ids
        if is_new:
            join = fake.date_between(start_date="-30d", end_date="today")
        else:
            join = fake.date_between(start_date="-6y", end_date="-45d")
        first = fake.first_name()
        last = fake.last_name()
        email = f"{first.lower()}.{last.lower()}{i}@ethara.ai"
        proj = random.choice(active_projects) if random.random() < 0.9 else None
        status = "active"
        if random.random() < 0.03:
            status = "on_leave"
        elif random.random() < 0.02:
            status = "inactive"

        emp = Employee(
            employee_code=f"EMP{i:05d}",
            name=f"{first} {last}",
            email=email,
            department=random.choice(DEPARTMENTS),
            role=random.choice(ROLES),
            join_date=join,
            is_new_joiner=is_new,
            status=status,
            project_id=proj.id if proj else None,
        )
        db.add(emp)
        employees.append(emp)
        if i % 500 == 0:
            db.flush()
    db.commit()
    for e in employees:
        db.refresh(e)
    return employees


def allocate_seats(db, employees: list[Employee], seats: list[Seat]) -> None:
    """Assign the first NUM_ALLOCATED non-new-joiner employees to seats."""
    eligible = [e for e in employees if not e.is_new_joiner and e.status == "active"]
    random.shuffle(eligible)
    to_allocate = eligible[:NUM_ALLOCATED]

    random.shuffle(seats)
    now = datetime.now(timezone.utc)
    for emp, seat in zip(to_allocate, seats):
        emp.seat_id = seat.id
        seat.status = "occupied"
        db.add(Allocation(employee_id=emp.id, seat_id=seat.id, allocated_at=now))

    # Mark 50 random still-available seats as reserved (e.g., for VIPs / meeting rooms).
    available_left = [s for s in seats if s.status == "available"]
    for s in random.sample(available_left, min(50, len(available_left))):
        s.status = "reserved"

    db.commit()


def run() -> None:
    random.seed(RNG_SEED)
    fake = Faker()
    Faker.seed(RNG_SEED)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        print("Resetting existing data...")
        reset(db)
        print("Creating buildings/floors/seats...")
        seats = build_infrastructure(db)
        print(f"  -> {len(seats)} seats")
        print("Creating projects...")
        projects = build_projects(db, fake)
        print(f"  -> {len(projects)} projects")
        print("Creating employees...")
        employees = build_employees(db, projects, fake)
        print(f"  -> {len(employees)} employees ({NUM_NEW_JOINERS} new joiners)")
        print("Allocating seats...")
        allocate_seats(db, employees, seats)
        occupied = sum(1 for s in seats if s.status == "occupied")
        reserved = sum(1 for s in seats if s.status == "reserved")
        available = sum(1 for s in seats if s.status == "available")
        print(
            f"  -> occupied={occupied}, reserved={reserved}, available={available}"
        )
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
