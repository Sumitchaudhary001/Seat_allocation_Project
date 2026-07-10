# Deployment Notes

Deployed as two independent services: a FastAPI backend and a Next.js frontend.

## Backend — Render (or Fly.io / Railway)

### Render (recommended free tier)

1. Push this repo to GitHub.
2. In Render, **New → Web Service** → connect the repo.
3. **Root directory:** `backend/`
4. **Build command:** `pip install -r requirements.txt`
5. **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Add a **PostgreSQL** instance in the same Render account. Copy its "Internal Database URL" and adapt the scheme to SQLAlchemy: `postgresql://…` → `postgresql+psycopg2://…`.
7. Set environment variables on the web service:
   - `DATABASE_URL` = the SQLAlchemy Postgres URL from step 6
   - `CORS_ORIGINS` = your deployed frontend URL, e.g. `https://ethara-frontend.vercel.app`
8. Deploy. Once the service is up, open a Render shell and run the seed **once**:
   ```
   python -m app.seed
   ```
9. Verify: `https://<service>.onrender.com/docs` shows Swagger UI.

### Alternative: Railway / Fly.io

Same shape — provide `DATABASE_URL` and `CORS_ORIGINS` env vars. On Fly.io, add a `fly.toml` with `internal_port = 8000` and a Dockerfile that runs `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## Frontend — Vercel (or Netlify)

1. In Vercel, **Add New → Project** → import the repo.
2. **Root directory:** `frontend/`
3. Framework preset: **Next.js** (auto-detected).
4. Set environment variable:
   - `NEXT_PUBLIC_API_BASE` = the backend URL from Render, e.g. `https://ethara-backend.onrender.com`
5. Deploy.
6. **Important:** after the first deploy, copy the Vercel URL and add it to the backend's `CORS_ORIGINS` env var (comma-separated if there are multiple), then redeploy the backend.

## Post-deploy sanity checks

- `GET /api/health` → `{"status":"ok"}`
- `GET /api/dashboard` returns totals > 0 (proves seed ran)
- Open the frontend URL — Dashboard should render with all cards populated
- Open `/ai` and try "how many new joiners without a seat" — should return an integer

## Custom domain (optional)

- Backend: attach a subdomain in Render (e.g. `api.ethara.example.com`) and update `NEXT_PUBLIC_API_BASE` accordingly.
- Frontend: attach in Vercel.

## Rollback

- **Backend**: Render keeps prior deploys; click "Rollback".
- **Frontend**: Vercel has instant rollback on any prior deployment.
- **Database**: Render Postgres has daily backups on paid tiers; on free tier take a manual `pg_dump` before schema migrations.
