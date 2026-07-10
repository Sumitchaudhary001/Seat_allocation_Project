# Ethara Seat Allocation & Project Mapping System

A full-stack application to manage seat allocation and project mapping for ~5,000 employees.
Built with **FastAPI + SQLAlchemy** on the backend and **Next.js 14 (App Router) + Tailwind CSS** on the frontend.
Ships with a seed script that generates 10 buildings, 5,000 seats, 40 projects, and 5,000 employees (200 new joiners).

---

## Feature checklist

| Requirement | Where |
| --- | --- |
| Employee management (CRUD, search, filter) | `backend/app/routers/employees.py`, `frontend/app/employees/page.tsx` |
| Project mapping (CRUD + headcount) | `backend/app/routers/projects.py`, `frontend/app/projects/page.tsx` |
| Seat allocation & release | `backend/app/routers/allocations.py`, `frontend/app/allocations/page.tsx` |
| New-joiner auto-allocation | `POST /api/allocations/onboard-new-joiners` |
| Search & filters (dept, project, building, floor, seat status, new-joiner flag) | Employees / Seats pages |
| Dashboard & analytics | `backend/app/routers/dashboard.py`, `frontend/app/page.tsx` |
| AI assistant / NL query | `backend/app/ai_parser.py`, `backend/app/routers/ai.py`, `frontend/app/ai/page.tsx` |
| REST APIs | Interactive docs at `/docs` (Swagger UI) |
| Seed data generator | `backend/app/seed.py` — 5k employees, ~5k seats, 40 projects |

---

## Repository layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + CORS + router include
│   │   ├── config.py          # env-driven settings (DB URL, CORS)
│   │   ├── database.py        # SQLAlchemy engine/session/Base
│   │   ├── models.py          # ORM: Building, Floor, Seat, Project, Employee, Allocation
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── crud.py            # allocation + release helpers
│   │   ├── ai_parser.py       # deterministic NL → intent parser
│   │   ├── seed.py            # generates all demo data
│   │   └── routers/           # employees, projects, seats, allocations, dashboard, ai
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx           # Dashboard
│   │   ├── employees/page.tsx
│   │   ├── projects/page.tsx
│   │   ├── seats/page.tsx
│   │   ├── allocations/page.tsx
│   │   └── ai/page.tsx
│   ├── components/            # Nav, StatCard
│   ├── lib/api.ts             # tiny fetch wrapper
│   └── package.json / tailwind.config.js / tsconfig.json
├── AI_PROMPTS.md              # Every AI prompt + manual fix applied
├── SCHEMA.md                  # ER diagram, tables, constraints, indexes
├── DEPLOYMENT.md              # Render + Vercel step-by-step
├── DEBUGGING.md               # Notable issues & fixes encountered
└── README.md
```

---

## Local setup

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # optional; SQLite works with no config
python -m app.seed              # generates the 5,000-employee dataset
uvicorn app.main:app --reload   # http://localhost:8000  ,  docs at /docs
```

macOS / Linux: `source .venv/bin/activate` and `cp .env.example .env`.

### 2. Frontend

In a **second** terminal:

```powershell
cd frontend
npm install
copy .env.example .env.local    # NEXT_PUBLIC_API_BASE=http://localhost:8000
npm run dev                     # http://localhost:3000
```

Open http://localhost:3000 — the dashboard should show the seeded metrics.

---

## Switching to PostgreSQL

The backend is SQLAlchemy-based, so it works with Postgres unchanged. Set `DATABASE_URL` in `backend/.env`:

```
DATABASE_URL=postgresql+psycopg2://ethara:ethara@localhost:5432/ethara
```

Then create the database and re-run the seed:

```powershell
python -m app.seed
```

`psycopg2-binary` is already in `requirements.txt`.

---

## API tour

Everything is documented interactively at **http://localhost:8000/docs**. Highlights:

| Method | Path | Purpose |
| --- | --- | --- |
| GET  | `/api/dashboard` | Aggregate metrics |
| GET  | `/api/employees` | List/filter/paginate |
| POST | `/api/employees` | Create |
| PATCH | `/api/employees/{id}` | Update |
| DELETE | `/api/employees/{id}` | Delete (auto-releases seat) |
| GET  | `/api/projects` | List projects with headcount |
| POST/PATCH/DELETE | `/api/projects/...` | CRUD |
| GET  | `/api/seats` | Filter by building/floor/status |
| GET  | `/api/seats/summary` | Per-building/floor status counts |
| GET  | `/api/seats/buildings` | Building list |
| POST | `/api/allocations/allocate` | Allocate a specific or any available seat |
| POST | `/api/allocations/release/{employee_id}` | Release a seat |
| POST | `/api/allocations/onboard-new-joiners?limit=100` | Batch auto-allocate |
| GET  | `/api/allocations/history/{employee_id}` | Audit trail |
| POST | `/api/ai/query` | NL query, returns interpreted intent + rows |
| GET  | `/api/ai/examples` | Example NL prompts |

### Example NL queries

* "How many new joiners without a seat?"
* "Show employees in project P001"
* "List available seats on floor 3"
* "How many seats are in Building A?"
* "Show engineering employees without a seat"
* "Count occupied seats in Building B"

---

## Business rules

* A seat can belong to at most one employee (`employees.seat_id` is `UNIQUE`).
* Allocating a seat to an employee who already has one automatically releases the previous seat.
* Releasing a seat closes the open `allocations` row (sets `released_at`) and marks the seat `available` again.
* Deleting an employee auto-releases their seat first.
* `new_joiner` employees have `is_new_joiner=True` and typically no seat until `onboard-new-joiners` is run.
* Only seats with `status='available'` are eligible for allocation.

---

## Documentation

- [Database schema](SCHEMA.md)
- [Deployment guide](DEPLOYMENT.md)
- [Debugging notes](DEBUGGING.md)
- [AI prompts used](AI_PROMPTS.md)

---

## Screenshots

Add screenshots of the running app under a `screenshots/` folder and reference them here, e.g.:

- `screenshots/dashboard.png`
- `screenshots/employees.png`
- `screenshots/seats.png`
- `screenshots/ai.png`

---

## License

Assessment project — for evaluation by Ethara only.
