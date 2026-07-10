# Debugging Notes

Issues encountered while building this project and how they were resolved.

## 1. `func.case` does not exist in SQLAlchemy 2.x

Initially wrote `func.sum(func.case((cond, 1), else_=0))` inside the dashboard aggregation. SQLAlchemy 2.x exposes `case` as a top-level construct, not under `func`.

**Fix:** `from sqlalchemy import case, func` and use `case(...)` directly.

## 2. Uniqueness of `employees.seat_id`

Making `seat_id` a `UNIQUE` column on `employees` gives us the "one seat per employee, one employee per seat" invariant for free at the DB layer, but it means we must **release the current seat before assigning a new one**, otherwise the second `INSERT`/`UPDATE` will violate the constraint.

**Fix:** `crud.allocate_seat` calls `release_seat(commit=False)` first if the employee already has a different seat.

## 3. Auto-releasing a seat on employee delete

Deleting an employee without releasing their seat would leave the seat in `occupied` state pointing at a non-existent employee once the FK cascade runs.

**Fix:** `DELETE /api/employees/{id}` calls `release_seat` before `db.delete(emp)`.

## 4. CORS blocked frontend calls in production

Once the frontend was deployed to Vercel, the browser blocked calls with `No 'Access-Control-Allow-Origin'` errors.

**Fix:** `CORS_ORIGINS` env var on the backend, comma-separated. `app.main` reads it via `config.py` and passes it to `CORSMiddleware`.

## 5. Windows `psycopg2-binary` install failed in some Python versions

`psycopg2-binary` sometimes has no wheel for the newest Python on Windows. The requirements guard for that (`platform_system != "Windows" or python_version >= "3.9"`); for pure local dev on SQLite it isn't needed.

**Fix:** default to SQLite locally; only need psycopg2 for Postgres deployments where wheels are widely available on Linux.

## 6. Seed script is slow with row-by-row commits

Committing 5,000 employees one at a time is painfully slow.

**Fix:** flush every 500 rows, single commit at the end. Seeding now completes in a few seconds.

## 7. FastAPI `joinedload` returned duplicate rows

Joining `employees → seat → floor → building` produced duplicated employee rows because of the many-to-one chain.

**Fix:** call `.unique()` on the scalars result before `.all()`.

## 8. NL parser was too eager on the word "in"

`"employees in project P001"` was originally mis-classified as a projects query because the parser saw the word "project". Added a guard: `if "project(s)" is present AND the phrase is not "in project" / "on project"`, treat as projects; otherwise treat as employees.

## 9. Next.js App Router env var must be prefixed

Client-side fetches in Next.js only see env vars prefixed with `NEXT_PUBLIC_`. Originally used `API_BASE` and got `undefined` in the browser.

**Fix:** renamed to `NEXT_PUBLIC_API_BASE`.

## 10. SQLite `check_same_thread`

FastAPI can share the same connection across worker threads, and SQLite rejects that by default with `SQLite objects created in a thread can only be used in that same thread`.

**Fix:** `create_engine(..., connect_args={"check_same_thread": False})` — only applied when the URL starts with `sqlite`.
