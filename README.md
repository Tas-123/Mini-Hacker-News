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

The frontend was deliberately refactored (Phases 10A–10C) into a small modular structure:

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
├── tests/             # unittest suite (32 tests)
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

#### Quick start — Windows CMD

From an initial setup (`copy .env.example .env`, then set `SECRET_KEY` and
`POSTGRES_PASSWORD`), the whole stack can be built, started, verified, and stopped
with plain Command Prompt commands:

```bat
cd /d E:\Mini-Hacker-News

docker --version
docker compose version

docker compose config --quiet
docker compose up -d

docker compose ps
docker ps

start http://localhost:8080

curl.exe http://localhost:8080/api/v1/health

curl.exe http://localhost:8080/api/v1/articles/critical-security-vulnerability-puts-enterprise-systems-at-risk

curl.exe "http://localhost:8080/api/v1/articles?q=malware"
```

Logs and shutdown:

```bat
docker compose logs --tail=100
docker compose logs --tail=100 backend
docker compose logs --tail=100 frontend
docker compose logs --tail=100 postgres

docker compose stop
docker compose up -d
```

> **Warning:** avoid `docker compose down -v` unless you intentionally want to
> remove Docker volumes — it can delete the PostgreSQL database data.

### Local development

```powershell
# Backend (from repo root, using the project venv)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps\backend --port 8001 --reload

# Frontend (proxies /api → http://127.0.0.1:8001)
cd apps\frontend
npm install
npm run dev        # http://localhost:5173
```

> Note: `vite.config.ts` proxies `/api` to `VITE_API_PROXY_TARGET` (default
> `http://127.0.0.1:8001`, a locally-run uvicorn backend). To develop against the
> Docker Compose stack instead, create `apps/frontend/.env` with
> `VITE_API_PROXY_TARGET=http://localhost:8080` (see `apps/frontend/.env.example`).

### Tests, build & lint

```powershell
# Backend tests (32 tests)
cd apps\backend
..\..\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend
cd apps\frontend
npm run build      # tsc -b && vite build
npm run lint       # oxlint
```

There is currently no automated frontend test framework; verification is build + lint +
manual/browser checks.

## DevSecOps & CI

A GitHub Actions workflow (`.github/workflows/ci-security.yml`) runs on every push to
`main` and every PR targeting `main`. It defines five parallel jobs: the backend
`unittest` suite (32 tests, in-memory SQLite — no Postgres service needed), frontend
`npm ci` + oxlint + production build (`tsc -b && vite build`), `pip-audit` on
`apps/backend/requirements.txt`, `npm audit --audit-level=high` on the frontend
lockfile, and a Gitleaks secret scan over full git history. All actions are pinned
to commit SHAs, permissions are `contents: read` only, each job has a 15-minute
timeout, and a concurrency group cancels stale runs on the same ref.

Current status: **implemented and syntax-verified locally; first GitHub run was
triggered by the push that introduced it — check the repo's Actions tab for the
authoritative result.** Local baseline at implementation time: 32/32 backend tests
pass, lint/build clean, 0 dependency vulnerabilities, 0 secrets found.

Known limitations: no Postgres service in CI (tests use SQLite overrides), no
coverage measurement, `npm audit` only fails on high/critical findings, and no
deployment job (verification only, by design). Full details, pipeline diagram, and
investigation guide: [`docs/DEVSECOPS_IMPLEMENTATION.md`](docs/DEVSECOPS_IMPLEMENTATION.md).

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

## Core user flows

Two visitor flows are traced end-to-end (database → API → proxy → React → UI)
in [`docs/CORE_ARTICLE_FLOW.md`](docs/CORE_ARTICLE_FLOW.md):

1. **Open an article** — homepage card click → `/article/:slug` →
   `GET /api/v1/articles/{slug}` → SQLAlchemy `published`-only query →
   `ArticlePage` renders title, Markdown body (or excerpt), category, author.
2. **Search** — homepage search box (350 ms debounce) or `/search?q=...` →
   `GET /api/v1/articles?q=...` → `title`/`excerpt` ILIKE filter → results or
   empty state.

## Documentation

- [`docs/CORE_ARTICLE_FLOW.md`](docs/CORE_ARTICLE_FLOW.md) — end-to-end trace of
  the article and search flows: architecture, sequence diagrams, layer
  responsibilities, setup commands, and verification evidence.
- [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) — phase history, verification evidence,
  known limitations, and current milestone status.
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — Docker Compose deployment runbook.

Completed milestones: frontend MVP (Phases 1–4), backend API + admin CMS (Phases 5–7),
RSS ingestion pipeline (Phase 8), containerized deployment (Phase 9), frontend foundation
refactor (Phase 10A), UI/UX + security hardening (Phases 10B–10C), core article-flow
documentation and verification (Phase 11), and the DevSecOps CI foundation (Phase 12A).
Presentation deliverables (technical deck + architecture guide) live under
`docs/presentation/` with a demo script in `docs/PRESENTATION_DEMO_GUIDE.md`.

## Known limitations & future work

- **SPA SEO:** metadata is set client-side; crawlers and social-preview bots that do not run
  JavaScript will not see per-article tags. Full SEO requires prerendering or SSR.
- **No sitemap:** a complete `sitemap.xml` needs a backend endpoint listing article URLs.
- **No frontend test suite:** only `oxlint` + `tsc` build checks exist.
- **Dev proxy target:** the Vite dev proxy defaults to `127.0.0.1:8001`; set
  `VITE_API_PROXY_TARGET` in `apps/frontend/.env` when developing against the
  Docker stack.
- **Login rate limiter** is in-memory per process (fine for single-instance local use).
- **RSS ingestion** is manual/on-demand; scheduled fetching is future work.
- HTTPS/domain deployment and VPS hosting are not yet configured.
