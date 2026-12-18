# Mini Hacker News

An independent, educational cybersecurity news portal inspired by the design and concept of
[The Hacker News](https://thehackernews.com). It is an original MVP — not a clone or scraper of
the original site — built to demonstrate a full-stack news platform with a public reading
experience and an admin editorial CMS.

## Features

### Public website

- Homepage with hero section, featured (editor's pick) story, latest-news list, trending
  sidebar, category filters, and pagination.
- Article detail pages with safe Markdown rendering (headings, lists, links, blockquotes,
  inline/block code, horizontal rules) and excerpt fallback for plain-text articles.
- Category browsing pages.
- Search with 350 ms input debounce and stale-request protection.
- Dynamic per-article SEO metadata (title, description, Open Graph, Twitter card, canonical).
- `robots.txt` for crawlers.
- Responsive layout and branded loading / empty / error states.

### Admin CMS (`/admin`)

- Admin login with HttpOnly cookie sessions and CSRF Origin checks.
- Article create / edit / delete with draft ↔ publish workflow and featured-article management.
- Category management.
- RSS source management (add / edit / toggle / delete) with feed preview and manual fetch.
- RSS item review queue with pending/converted filters and one-click draft conversion.

### Backend

- FastAPI REST API (`/api/v1`) with public and admin route groups.
- PostgreSQL persistence via SQLAlchemy 2 + Alembic migrations.
- Argon2 password hashing, JWT-backed cookie sessions, login rate limiting.
- RSS/Atom ingestion with SSRF protections (scheme/IP/DNS/redirect validation), deduplication,
  and conditional fetches.

### Deployment

- Docker Compose stack: `postgres` → `migrate` (Alembic) → `backend` (Uvicorn, internal only)
  → `frontend` (Nginx serving the SPA and proxying `/api`).
- Local production-like deployment at `http://localhost:8080`.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite 8, React Router 7, react-markdown 10, oxlint |
| Backend | Python 3.14, FastAPI 0.168, SQLAlchemy 2.1, Alembic, Pydantic v2, Uvicorn, PyJWT, pwdlib (Argon2), psycopg 3 |
| Database | PostgreSQL 16 |
| Infrastructure | Docker / Docker Compose, Nginx 1.27, Node 24 (build stage) |

Exact pinned versions live in `apps/frontend/package.json`,
`apps/frontend/package-lock.json`, and `apps/backend/requirements.txt`.

## Architecture

```mermaid
flowchart LR
    Browser["Browser (React SPA)"] -->|"/ (static + SPA fallback)"| Nginx["frontend container<br/>nginx :80 → host ${WEB_PORT:-8080}"]
    Browser -->|"/api/v1/*"| Nginx
    Nginx -->|"proxy_pass"| Backend["backend container<br/>FastAPI / Uvicorn :8000 (internal)"]
    Migrate["migrate (one-shot)<br/>alembic upgrade head"] --> PG[("postgres :5432<br/>named volume postgres_data")]
    Backend --> PG
    DevVite["Vite dev server :5173<br/>(optional)"] -.->|"/api proxy → 127.0.0.1:8001"| BackendDev["local uvicorn dev backend"]
    BackendDev --> PG
```

- Public pages call `/api/v1/articles`, `/categories`, `/health`.
- Admin pages call `/api/v1/admin/*` and `/api/v1/auth/*` with `credentials: "include"`;
  state-changing requests are CSRF-protected by Origin checks.
- The backend container has no published host port — the API is reachable only through Nginx
  (or the local dev proxy).

## Frontend architecture

The frontend was deliberately refactored (Phases 10A–10B) into a small modular structure:

```text
apps/frontend/src/
├── api/
│   ├── client.ts        # shared apiRequest + ApiError (JSON parsing, 204, credentials, signals)
│   ├── news.ts          # public article/category endpoints
│   ├── admin.ts         # admin article/category endpoints
│   ├── auth.ts          # login / logout / current user
│   └── rss.ts           # admin RSS endpoints
├── components/
│   ├── ui/              # presentational: ArticleCard, EmptyState, LoadingState,
│   │                    # Pagination, MarkdownContent
│   ├── admin/           # ArticleForm, CategoryManager, RssManager
│   ├── auth/            # RequireAdmin route guard
│   ├── error/           # ErrorBoundary (app-level, resets on navigation)
│   └── layout/          # Header, Footer
├── hooks/
│   ├── useApiResource.ts  # generic fetch + loading/error/abort/stale-key handling
│   └── useSeoMeta.ts      # document title / OG / Twitter / canonical management
├── data/
│   └── trending.ts      # static "Trending now" sidebar data
├── pages/               # route-level pages (Home, Article, Category, Search,
│                        # AdminLogin, Admin, NotFound)
├── types/
│   └── api.ts           # shared API DTO types
├── App.tsx / App.css / index.css / main.tsx
└── index.html
```

Responsibilities: `api/` owns all HTTP concerns; `components/ui/` stays presentational;
`hooks/` holds reusable data/SEO logic; `pages/` compose routes. This is a practical modular
architecture — not every component is fully decomposed, and `AdminPage`/`RssManager` intentionally
keep imperative mutation-driven reloads rather than the fetch hook.

Benefits: deduplicated request handling and UI markup, single typed DTO source, easier feature
work, and preserved visual design (no CSS framework was introduced).

## Backend architecture

```text
apps/backend/
├── app/
│   ├── api/v1/        # route modules: articles, categories, auth, health,
│   │                  # admin_articles, admin_categories, admin_rss
│   ├── core/          # config (pydantic-settings), database engine/session,
│   │                  # security (Argon2, JWT, login rate limiter, CSRF origin check)
│   ├── db/            # seed.py, create_admin.py (ops scripts)
│   ├── models/        # SQLAlchemy models: user, category, article, rss_source, rss_item
│   ├── schemas/       # Pydantic request/response DTOs
│   ├── services/      # rss_fetcher.py (feed parsing + ingestion logic)
│   └── main.py        # FastAPI app factory
├── alembic/ + alembic.ini   # migrations
├── tests/             # unittest suite (22 tests)
└── requirements.txt
```

## Getting started

### Prerequisites

- Docker Desktop with Linux containers and `docker compose` v2 (for the full stack), **or**
- Python 3.14 + a virtualenv and Node.js 24+ (for local development).

### Docker Compose (recommended — mirrors production)

```powershell
Copy-Item .env.example .env   # then set SECRET_KEY and POSTGRES_PASSWORD
docker compose build
docker compose up -d
docker compose ps             # wait for all services "healthy"
```

Open <http://localhost:8080> (`WEB_PORT` in `.env` changes the host port).
Health check: `curl http://localhost:8080/api/v1/health` → `{"status":"ok","database":"connected"}`.

Create the first admin user (interactive or via env vars):

```powershell
.\.venv\Scripts\python.exe apps\backend\app\db\create_admin.py
# or: docker compose exec backend python app/db/create_admin.py
```

Full deployment details (env vars, backups, HTTPS notes): [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

### Local development

```powershell
# Backend (from repo root, using the project venv)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps\backend --port 8001 --reload

# Frontend (proxies /api → http://127.0.0.1:8001)
cd apps\frontend
npm install
npm run dev        # http://localhost:5173
```

> Note: `vite.config.ts` proxies `/api` to `127.0.0.1:8001`. If you use the Docker stack
> instead, either run a local backend on `8001` or temporarily point the proxy at
> `http://localhost:8080` (nginx also serves `/api`).

### Tests, build & lint

```powershell
# Backend tests (22 tests)
cd apps\backend
..\..\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend
cd apps\frontend
npm run build      # tsc -b && vite build
npm run lint       # oxlint
```

There is currently no automated frontend test framework; verification is build + lint +
manual/browser checks.

## Development workflow

Work proceeds in scoped, documented phases (see `docs/PROJECT_STATUS.md`):

1. Review architecture docs and current phase scope.
2. Plan a minimal, behavior-preserving change.
3. Implement without unnecessary rewrites or new dependencies.
4. Run backend tests, frontend build, and lint.
5. Verify API and UI behavior (browser checks where safe).
6. Record evidence and limitations in `docs/PROJECT_STATUS.md`.
7. Independent review → user approval → commit/push.

Changes are reviewed and verified before merging; phases are approved by the project owner.

## Documentation

- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) — phase history, verification evidence,
  known limitations, and current milestone status.
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — Docker Compose deployment runbook.

Completed milestones: frontend MVP (Phases 1–4), backend API + admin CMS (Phases 5–7),
RSS ingestion pipeline (Phase 8), containerized deployment (Phase 9), frontend foundation
refactor (Phase 10A), and content/SEO/error-handling improvements (Phase 10B).

## Known limitations & future work

- **SPA SEO:** metadata is set client-side; crawlers and social-preview bots that do not run
  JavaScript will not see per-article tags. Full SEO requires prerendering or SSR.
- **No sitemap:** a complete `sitemap.xml` needs a backend endpoint listing article URLs.
- **No frontend test suite:** only `oxlint` + `tsc` build checks exist.
- **Dev proxy caveat:** the Vite dev proxy targets `127.0.0.1:8001`; ensure a current backend
  runs there for local development.
- **Login rate limiter** is in-memory per process (fine for single-instance local use).
- **RSS ingestion** is manual/on-demand; scheduled fetching is future work.
- HTTPS/domain deployment and VPS hosting are not yet configured.
