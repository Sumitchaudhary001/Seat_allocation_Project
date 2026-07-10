# AI_PROMPTS.md

This project was scaffolded with the help of **GitHub Copilot (Claude Opus 4.7)** in VS Code Agent mode. All AI usage is documented below with the prompt, the output that was accepted, the manual fixes applied, and how each piece was validated.

---

## Prompt 1 — Overall scaffold

**Prompt (summarized):**
> Build a full-stack "Ethara Seat Allocation & Project Mapping" system for ~5,000 employees. Stack: FastAPI + SQLAlchemy backend, Next.js 14 App Router + Tailwind frontend, SQLite for local (Postgres-ready). Requirements: employee management, project mapping, seat allocation/release, new-joiner allocation, search/filter, dashboard/analytics, rule-based NL query assistant (no LLM key needed), REST APIs with Swagger, seed data for 5k employees.

**AI output accepted:**
- Directory layout (`backend/app/{models,schemas,crud,routers,ai_parser,seed}.py`, `frontend/app/*` with App Router).
- Choice of six-table schema: Building → Floor → Seat, Project, Employee (with `project_id` + `seat_id`), Allocation (history).
- Reset-and-repopulate seed script with 10 buildings × 5 floors × 100 seats = 5,000 seats, 40 projects, 5,000 employees, 200 flagged `is_new_joiner`.

**Manual fixes:**
- Rejected the AI's first draft that used `func.case(...)` — SQLAlchemy 2.x exports `case` at the top level. Replaced with `from sqlalchemy import case, func`.
- Added `.unique()` after joined-loaded scalar results (deduplicates rows from many-to-one joins).
- Set `check_same_thread=False` only when the DB URL is SQLite, not unconditionally.

**Validation:** Manually ran `python -m app.seed` and `uvicorn app.main:app`, confirmed `/docs` renders all endpoints and `/api/dashboard` returns totals that match seed counts.

---

## Prompt 2 — Business rules for allocations

**Prompt:**
> Given the schema, write CRUD helpers that enforce: (1) a seat maps to at most one employee, (2) allocating a seat to an employee who already has one auto-releases the previous seat, (3) releasing a seat closes the open `allocations` row (sets `released_at`), sets seat back to `available`, and clears `employees.seat_id`, (4) deleting an employee auto-releases their seat.

**AI output accepted:** `allocate_seat` / `release_seat` in `backend/app/crud.py`, with the "release-then-allocate" sequence guarded by `if employee.seat_id and employee.seat_id != seat.id`.

**Manual fixes:**
- Added a `commit=False` flag on `release_seat` so it can be called mid-transaction from `allocate_seat` without half-committing.
- Made the "close open allocation" query filter `released_at IS NULL` so a re-release doesn't accidentally close an already-closed row.
- Added the DB-level uniqueness on `employees.seat_id` so the invariant is enforced even if the API is bypassed.

**Validation:**
- `POST /api/allocations/allocate` with an occupied seat → 409.
- Allocated, released, re-allocated the same employee to a different seat and verified `allocations` table has two closed rows and one open row.

---

## Prompt 3 — NL query parser

**Prompt:**
> Write a *deterministic, rule-based* natural-language parser for questions like "how many new joiners without a seat", "employees in project P001", "available seats on floor 3", "count occupied seats in Building B". Return an intent dict `{entity, aggregate, filters}` that a router can execute against SQLAlchemy. No external LLM.

**AI output accepted:** `backend/app/ai_parser.py` with regex passes for entity detection, aggregate detection (`how many` / `count`), department vocabulary lookup, project code (`p\d{2,4}`), building letter, ordinal floor (`3rd floor` or `floor 3`), new-joiner flag, has-seat / without-seat.

**Manual fixes:**
- The first draft mis-routed "employees in project P001" to the `projects` entity because "project" appeared in the query. Added a guard that ignores "in project" / "on project" when picking the entity.
- Made the "allocated" keyword only trigger when "unallocated" is not present (`"allocated" in lower and "unallocated" not in lower`), otherwise it flipped the filter.
- Added an "examples" endpoint (`GET /api/ai/examples`) so the frontend can render clickable prompts — helps non-technical reviewers try the feature quickly.

**Validation:** Manually ran ~15 different prompts against `/api/ai/query` from Swagger, checked `interpreted.filters` matched what a human would extract, and checked `count` against direct SQL.

---

## Prompt 4 — Dashboard aggregation

**Prompt:**
> Compute in one endpoint: total/active employees, new-joiner counts (with and without a seat), total/active projects, seat counts by status (available/occupied/reserved), utilization %, per-building seat totals + utilization, per-department employee counts, top-10 projects by headcount.

**AI output accepted:** `backend/app/routers/dashboard.py` — a single endpoint doing 5 small aggregate `SELECT`s and returning them in a typed `DashboardStats` schema.

**Manual fixes:**
- Replaced `func.case` with `case` (SA 2.x, see above).
- Coerced `sum(...)` results with `int(occ or 0)` because SQLite returns `Decimal` / `None` inconsistently for empty groups.

**Validation:** Ran the seed, called `/api/dashboard`, and confirmed `total_seats == 5000`, `total_employees == 5000`, and per-building totals sum back to `total_seats`.

---

## Prompt 5 — Next.js frontend

**Prompt:**
> Build a Next.js 14 App Router UI with Tailwind, six pages: Dashboard (stat cards + tables), Employees (search + filters + allocate/release buttons), Projects (list with headcount), Seats (grid coloured by status + filters), Allocations (batch onboard + manual allocate/release), AI Assistant (text box + clickable examples + result table). Keep it plain fetch, no state management library.

**AI output accepted:** All six pages under `frontend/app/**/page.tsx`, shared `Nav` and `StatCard` components, `lib/api.ts` with typed `apiGet/Post/Patch/Delete`.

**Manual fixes:**
- Renamed the env var to `NEXT_PUBLIC_API_BASE` — client components in App Router can't read non-prefixed env vars.
- Added `cache: "no-store"` on all fetches — otherwise Next.js aggressively caches API responses in dev and the dashboard shows stale data.
- Removed the AI's first draft `useSWR` dependency — kept the frontend zero-runtime-deps beyond React/Next/Tailwind for a smaller install and faster reviewer setup.

**Validation:** Ran `npm run dev` against a locally-seeded backend, verified all six pages render, filters submit, and the AI page can round-trip prompts.

---

## Prompt 6 — Seed data

**Prompt:**
> Write an idempotent seed script that wipes the DB and generates 10 buildings × 5 floors × 100 seats, 40 projects, 5,000 employees (200 flagged is_new_joiner), and allocates ~4,000 non-new-joiner active employees to seats, marks 50 remaining seats as reserved.

**AI output accepted:** `backend/app/seed.py` using Faker with a fixed seed (`RNG_SEED = 42`) for reproducibility.

**Manual fixes:**
- Batched `db.flush()` every 500 employees to avoid a single 5,000-row commit blowup on SQLite.
- Ensured allocation only touches `status == "active"` non-new-joiner employees — otherwise the "new joiners without a seat" dashboard metric would collapse to zero.

**Validation:** Re-ran the seed twice in a row — got identical counts and no unique-constraint violations. Confirmed `new_joiners=200`, `new_joiners_without_seat=200`, `occupied ≈ 4000`, `reserved = 50`.

---

## Prompt 7 — Docs

**Prompt:**
> Produce README.md, SCHEMA.md (with a mermaid ER diagram), DEPLOYMENT.md (Render backend + Vercel frontend), DEBUGGING.md (numbered list of issues + fixes).

**AI output accepted:** All four docs.

**Manual fixes:**
- Trimmed the AI's optimistic "one-click deploy" language and replaced it with the actual required env vars (`DATABASE_URL`, `CORS_ORIGINS`, `NEXT_PUBLIC_API_BASE`) and the post-deploy `python -m app.seed` step, which the AI forgot the first time.

---

## What was written entirely by me (no AI)

- Choice of tech stack, DB shape, and the "release-before-allocate" invariant.
- The list of NL query examples surfaced to users on the AI page.
- Every "manual fix" line in this document (verified by running the code, not guessed).

## What was verified by the AI's own testing tools

Everything the AI generated was compiled/imported locally to catch missing imports and typos before this document was finalized.
