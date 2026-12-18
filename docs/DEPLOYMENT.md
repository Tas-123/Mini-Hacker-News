# Mini Hacker News — Deployment Guide

Production-like containerized deployment using Docker Compose and Nginx.
Target: **local Windows machine with Docker Desktop** (Linux containers).

> Scope: local Docker Compose deployment over plain HTTP.
> VPS deployment, domain names, and HTTPS certificate provisioning are future work (see "HTTP vs HTTPS" below).

---

## Architecture

```
Browser ──► frontend (nginx:80, host port ${WEB_PORT:-8080})
              ├── /            → static React build (SPA fallback to index.html)
              └── /api/*       → proxy_pass http://backend:8000  (FastAPI/Uvicorn)
                                        │
backend (uvicorn, internal only) ──► migrate (one-shot alembic upgrade head)
                                        │
postgres (postgres:16-alpine, internal + loopback-only host port 5433)
```

- `postgres` — existing service, **unchanged**. Named volume `postgres_data` holds all data. Host port `127.0.0.1:5433` (loopback only) is kept for local admin access.
- `migrate` — one-shot service running `alembic upgrade head` before the backend starts. Never runs downgrades; exits after success.
- `backend` — FastAPI on container port `8000`, **no host port published** (only reachable via nginx).
- `frontend` — multi-stage build (Node → `npm run build` → nginx serves `dist/`).

Startup order is enforced by Compose health conditions:
`postgres (healthy)` → `migrate (completed)` → `backend (healthy)` → `frontend`.

---

## Prerequisites

- Docker Desktop for Windows (Linux containers), `docker compose` v2.
- `.env` file at the repository root (copy from `.env.example`).
- Sufficient free disk space on the drive hosting the Docker Desktop VM disk (images + build cache).

---

## Environment variables

All secrets come from `.env` (gitignored — never commit it, never bake it into images).

| Variable | Required | Notes |
|---|---|---|
| `APP_ENV` | yes | `development` for local HTTP; `production` requires HTTPS (see below) |
| `SECRET_KEY` | yes | Long random string (≥32 chars). `production` rejects weak/placeholder values |
| `CORS_ORIGINS` | yes | Dev origins, e.g. `http://localhost:5173,http://127.0.0.1:5173`. Compose **appends** `http(s)://localhost:${WEB_PORT}` automatically for the deployed origin |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | yes | Existing database credentials — do not change for an existing volume |
| `DATABASE_URL` | dev only | Host-side URL (`127.0.0.1:5433`) for local dev processes. **Containers ignore it** — compose injects `postgres:5432` internally |
| `WEB_PORT` | optional | Host port for the frontend (default `8080`) |

Generate a secret example (PowerShell):

```powershell
-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
```

---

## Build & start

```powershell
# 1. Configure environment
Copy-Item .env.example .env   # then edit SECRET_KEY / passwords

# 2. Build images (first run downloads base images — needs free disk space)
docker compose build

# 3. Start the stack (postgres -> migrate -> backend -> frontend)
docker compose up -d

# 4. Verify
docker compose ps
docker compose logs migrate
docker compose logs backend
```

Open `http://localhost:8080` (or your `WEB_PORT`).

---

## Migrations

- `docker compose run --rm migrate` runs `alembic upgrade head` on demand.
- On `docker compose up`, the `migrate` service runs automatically **once** and the backend waits for `service_completed_successfully`.
- Migrations are forward-only (`upgrade head`); there is no automatic downgrade path.

---

## Health checks & logs

```powershell
docker compose ps                      # STATUS column shows health
docker inspect mini-hacker-news-backend --format "{{.State.Health.Status}}"
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs migrate            # one-shot; shows applied migrations
```

Backend health endpoint (internal): `GET /api/v1/health` → `{"status":"ok","database":"connected"}`.
Through nginx: `curl http://localhost:8080/api/v1/health`.

---

## Stop / restart / redeploy

```powershell
docker compose stop          # stop without removing containers
docker compose start         # start again (migrate re-runs; alembic is idempotent)
docker compose down          # stop AND remove containers (volumes/data are KEPT)
docker compose down -v       # DESTRUCTIVE: also deletes postgres_data — do NOT use
```

After code changes:

```powershell
docker compose up -d --build     # rebuild changed images and restart
docker compose logs -f backend   # watch startup
```

---

## Database backup & restore

Backup (while postgres is running):

```powershell
docker exec mini-hacker-news-postgres pg_dump -U mini_hn_user mini_hacker_news -Fc -f /tmp/mhn.dump
docker cp mini-hacker-news-postgres:/tmp/mhn.dump .\backups\mhn-$(Get-Date -Format yyyyMMdd).dump
```

Restore (into the same database — overwrites data, confirm first):

```powershell
docker cp .\backups\mhn-YYYYMMDD.dump mini-hacker-news-postgres:/tmp/mhn.dump
docker exec mini-hacker-news-postgres pg_restore -U mini_hn_user -d mini_hacker_news --clean --if-exists /tmp/mhn.dump
```

The `postgres_data` named volume persists across `docker compose down` (without `-v`) and container recreation.

---

## HTTP vs HTTPS

- **Local deployment is plain HTTP.** With `APP_ENV=development`, the auth cookie is `Secure=false`, so login works on `http://localhost:8080`.
- **Future HTTPS/VPS:** set `APP_ENV=production` (enforces a strong `SECRET_KEY`, enables `Secure` cookies, disables `/docs`+`/openapi.json`, and drops loopback CORS origins), terminate TLS at a reverse proxy/load balancer, and set `CORS_ORIGINS` to the real `https://` origin. Nginx config can then add `listen 443 ssl` + certificate paths, or TLS can be terminated upstream.

### Security notes (Phase 10C)

- Nginx rate-limits `POST /api/v1/auth/login` to 5 req/min per client IP (burst 3) → HTTP 429.
- `/auth/login` requires a trusted `Origin`/`Referer` header (non-browser clients must send one).
- The backend trusts `X-Real-IP` for rate-limit keys only from the private nginx hop; do not expose the backend port directly without revisiting `app/api/v1/auth.py::_client_key`.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `docker compose build` fails with `read-only file system` / no space | Docker Desktop VM disk full (host C: at 100%) | Free disk space, then retry |
| Backend unhealthy, logs show `could not translate host name "postgres"` | Backend started before postgres ready | `docker compose up -d` again; health conditions handle ordering |
| Login works but admin POST returns `403 Untrusted request origin` | `CORS_ORIGINS` lacks the deployed origin | Ensure `WEB_PORT` matches the URL you use; compose appends `localhost/127.0.0.1:$WEB_PORT` automatically |
| `SECRET_KEY must be set` | `.env` missing or var unset | Copy `.env.example` → `.env` and fill values |
| Blank page / 404 on refresh of `/admin` | SPA fallback broken | Check `frontend` container logs; `nginx.conf` must contain `try_files $uri $uri/ /index.html` |
| RSS fetch fails in UI | Egress blocked or feed URL rejected by SSRF rules | Check backend logs; only public http(s) feeds are allowed |
| `docker compose ps` shows migrate exited non-zero | Alembic error (DB unreachable or bad migration) | `docker compose logs migrate`; verify postgres health first |

---

## Dev workflow (unchanged)

Local development still uses Vite (`npm run dev`, port 5173) + local Uvicorn + the same Postgres container on `127.0.0.1:5433`. The Compose stack is an additional, independent deployment — it shares the same database volume, so data is identical in both.
