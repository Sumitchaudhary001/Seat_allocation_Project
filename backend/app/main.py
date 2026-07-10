"""FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import Base, engine
from .routers import ai, allocations, dashboard, employees, projects, seats

settings = get_settings()

# Auto-create tables on startup (fine for demo; use Alembic in prod).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Ethara Seat Allocation & Project Mapping API",
    version="1.0.0",
    description=(
        "REST API for managing seat allocation, project mapping, "
        "new joiner onboarding, and NL query for ~5,000 employees."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "service": "ethara-seat-allocation",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


@app.get("/api/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}


app.include_router(employees.router)
app.include_router(projects.router)
app.include_router(seats.router)
app.include_router(allocations.router)
app.include_router(dashboard.router)
app.include_router(ai.router)
