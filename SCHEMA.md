# Database Schema

## Overview

Six tables, all defined declaratively in [backend/app/models.py](backend/app/models.py) using SQLAlchemy 2.x. The schema is portable between SQLite (local default) and PostgreSQL (production).

```mermaid
erDiagram
    BUILDINGS ||--o{ FLOORS : has
    FLOORS ||--o{ SEATS : has
    SEATS ||--o| EMPLOYEES : occupied_by
    PROJECTS ||--o{ EMPLOYEES : employs
    EMPLOYEES ||--o{ ALLOCATIONS : history
    SEATS ||--o{ ALLOCATIONS : history

    BUILDINGS {
        int id PK
        string name UK
        string city
    }
    FLOORS {
        int id PK
        int building_id FK
        int floor_number
    }
    SEATS {
        int id PK
        int floor_id FK
        string seat_code UK
        string status
    }
    PROJECTS {
        int id PK
        string code UK
        string name
        string department
        string manager_name
        date start_date
        date end_date
        string status
    }
    EMPLOYEES {
        int id PK
        string employee_code UK
        string name
        string email UK
        string department
        string role
        date join_date
        bool is_new_joiner
        string status
        int project_id FK
        int seat_id FK UK
    }
    ALLOCATIONS {
        int id PK
        int employee_id FK
        int seat_id FK
        datetime allocated_at
        datetime released_at
    }
```

## Tables

### `buildings`
| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| name | varchar(64) | **unique** — e.g. "Building A" |
| city | varchar(64) | e.g. "Gurugram" |

### `floors`
| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| building_id | int FK → buildings.id | |
| floor_number | int | UNIQUE together with `building_id` |

### `seats`
| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| floor_id | int FK → floors.id | |
| seat_code | varchar(32) | **unique** — e.g. `A-01-005` |
| status | varchar(16) | `available` \| `occupied` \| `reserved` \| `maintenance` |

### `projects`
| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| code | varchar(16) | **unique** — e.g. `P001` |
| name | varchar(128) | |
| department | varchar(64) | |
| manager_name | varchar(128) | |
| start_date | date | |
| end_date | date NULL | |
| status | varchar(16) | `active` \| `on_hold` \| `completed` |

### `employees`
| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| employee_code | varchar(16) | **unique** — e.g. `EMP00001` |
| name | varchar(128) | |
| email | varchar(128) | **unique** |
| department | varchar(64) | |
| role | varchar(64) | |
| join_date | date | |
| is_new_joiner | boolean | |
| status | varchar(16) | `active` \| `inactive` \| `on_leave` |
| project_id | int FK → projects.id | NULL allowed (unassigned) |
| seat_id | int FK → seats.id | **unique** — an employee has at most one seat |

### `allocations`
Append-only audit log for the full seat history.

| Column | Type | Notes |
| --- | --- | --- |
| id | int PK | |
| employee_id | int FK → employees.id | |
| seat_id | int FK → seats.id | |
| allocated_at | datetime | server default `now()` |
| released_at | datetime NULL | set when the seat is released |

## Constraints & invariants

* `seats.seat_code`, `employees.employee_code`, `employees.email`, `projects.code`, `buildings.name` are all globally unique.
* `employees.seat_id` is unique — a seat can belong to at most one employee at a time.
* `(building_id, floor_number)` is unique in `floors`.
* When an allocation is opened, `seats.status` is set to `occupied` and `employees.seat_id` is set.
* When an allocation is closed, `allocations.released_at` is set, `seats.status` becomes `available`, and `employees.seat_id` becomes `NULL`.
* Deleting an employee auto-releases their seat first.
* Deleting a project detaches (nulls out) `employees.project_id`.

## Recommended indexes (Postgres)

The unique constraints above already create indexes. For heavy production usage also add:

```sql
CREATE INDEX ix_employees_department ON employees(department);
CREATE INDEX ix_employees_project_id ON employees(project_id);
CREATE INDEX ix_employees_is_new_joiner ON employees(is_new_joiner);
CREATE INDEX ix_seats_status ON seats(status);
CREATE INDEX ix_allocations_employee_id ON allocations(employee_id);
```
