# Presentation & Live Demo Guide — Mini Hacker News

Prepared for a senior-level project presentation and live demonstration.
All commands, URLs, function names, and test results below were verified against
the actual repository and the running Docker deployment — nothing is invented.

Companion deep-dive: [`CORE_ARTICLE_FLOW.md`](CORE_ARTICLE_FLOW.md).

---

## 1. Presentation Objective

Demonstrate that Mini Hacker News is a **complete, working full-stack
application** — not a mockup — by tracing real user interactions from the
browser all the way to PostgreSQL and back, and by showing the engineering
quality underneath (tests, security, documentation).

**Core message:** every pixel on screen is backed by a real database row,
a typed API contract, and automated test coverage.

---

## 2. Six-Slide Outline

1. **Title** — Mini Hacker News: a full-stack cybersecurity news MVP.
   Stack: React 19 + FastAPI + SQLAlchemy + PostgreSQL 16 + Nginx + Docker.
2. **What it does** — public news site (browse, read, search) + admin CMS
   (articles, categories, RSS ingestion). Original project, not a clone.
3. **Architecture** — one diagram: Browser → Nginx → FastAPI → SQLAlchemy →
   PostgreSQL (see §4). Emphasize: backend has *no* published port; API is
   reachable only through Nginx.
4. **Live flow 1 — article click** — the 15-step pipeline (§5). Highlight the
   `status == "published"` SQL filter and `joinedload` category fetch.
5. **Live flow 2 — search** — debounce → `ILIKE` query → results/empty state
   (§6). Highlight stale-request abort protection in `useApiResource`.
6. **Quality & evidence** — 32/32 backend tests, lint+build clean, Docker
   health checks, security hardening (Argon2, HttpOnly JWT, CSRF Origin,
   rate limits, SSRF guards). Honest limitations slide optional.

---

## 3. Verified Environment

| Item | Verified value |
|---|---|
| App URL | `http://localhost:8080` (`WEB_PORT` in `.env`) |
| Health endpoint | `http://localhost:8080/api/v1/health` → `{"status":"ok","database":"connected"}` |
| Demo article | `/article/critical-security-vulnerability-puts-enterprise-systems-at-risk` |
| Demo search | `malware` → 1 result; `zzzznomatch` → empty state |
| Containers | `mini-hacker-news-{frontend,backend,postgres}` — all healthy |
| Backend tests | **32/32 pass** |
| Frontend | `npm run lint` clean, `npm run build` succeeds |

---

## 4. Architecture Overview

```mermaid
flowchart LR
    Browser([Browser]) -->|"/ static + SPA fallback"| Nginx["frontend container<br/>nginx :80 → host :8080"]
    Browser -->|"/api/v1/*"| Nginx
    Nginx -->|"proxy_pass + X-Real-IP/XFF"| FastAPI["backend container<br/>FastAPI/Uvicorn :8000 (internal)"]
    FastAPI -->|"select/joinedload"| SA[SQLAlchemy ORM]
    SA --> PG[("postgres:16-alpine<br/>named volume postgres_data")]
    PG --> SA --> FastAPI -->|"ArticleDetail JSON"| Nginx --> Browser
    Migrate["migrate (one-shot)<br/>alembic upgrade head"] --> PG
```

Key talking points:

- **Backend has no published host port** — the API is only reachable through
  Nginx (`docker-compose.yml:34-53`, `nginx.conf:38-46`).
- Compose health ordering: `postgres (healthy)` → `migrate (completed)` →
  `backend (healthy)` → `frontend`.
- The `postgres_data` named volume survives `docker compose down`.

---

## 5. Demo A — Article Click

### Live sequence (all verified in browser during Phase 11B)

| Step | User sees | Technical responsibility |
|---|---|---|
| 1 | Homepage with article cards | `HomePage.tsx` + `useApiResource(fetchArticles)` → `GET /api/v1/articles?page=1&page_size=4` |
| 2 | Click "Critical security vulnerability…" card | `ArticleCard.tsx:11` `<Link to={/article/${slug}}>` |
| 3 | URL becomes `/article/<slug>` | React Router `App.tsx:20`; nginx SPA fallback serves `index.html` (`nginx.conf:56-59`) |
| 4 | Loading spinner | `ArticlePage.tsx:42-57` + `LoadingState` |
| 5 | Article page: ⚠ icon, **VULNERABILITIES**, title, excerpt, "Editorial Team", "5 min read" | `ArticlePage.tsx:97-130` |

### The request path to explain verbally

`useParams()` → `useApiResource` (`hooks/useApiResource.ts`) →
`fetchArticleBySlug` (`api/news.ts:37`) → `apiRequest` (`api/client.ts:19`) →
browser `fetch('/api/v1/articles/<slug>')` → nginx `location /api/` proxy →
FastAPI `get_article` (`api/v1/articles.py:74`) →
`select(Article).options(joinedload(Article.category)).where(slug=…, status='published')`
→ PostgreSQL → `ArticleDetail.model_validate` → JSON → React state → render.

**Talking points:** drafts are invisible because the SQL `WHERE` clause
excludes them; the category is eager-loaded in the *same* query (no N+1);
`content` is NULL for this article so the page falls back to `excerpt`
(`ArticlePage.tsx:115-119`); `useSeoMeta` updates the browser tab title.

---

## 6. Demo B — Search

### Live sequence (verified)

| Step | User sees | Technical responsibility |
|---|---|---|
| 1 | Homepage search box, type `malware` | `HomePage.tsx:184-208` `onChange` → `changeSearch` |
| 2 | ~350 ms pause → list filters to 1 article | debounce `HomePage.tsx:54-57` → `fetchArticles({q})` |
| 3 | Only "Researchers uncover a new malware distribution technique" remains | `list_articles` `articles.py:16` — `title/excerpt ILIKE '%malware%'` + `status='published'` |
| 4 | Press Enter → `/search?q=malware` | `SearchPage.tsx` `useSearchParams` → `fetchArticles({q, pageSize:50})` |
| 5 | "Search: malware", "1 ARTICLES", result card | `SearchPage.tsx:64-69` |
| 6 | Search `zzzznomatch` | `total:0` → `EmptyState` "No stories found" (`SearchPage.tsx:70-81`) |

**Talking points:** the 350 ms debounce collapses keystrokes into one request;
`useApiResource` aborts stale in-flight requests (`AbortController`) so fast
typing can't show outdated results; drafts can never appear in search results.

---

## 7. Layer Responsibilities (one-line each)

- **React pages/components** — render UI from typed JSON; own view state only.
- **React Router** — maps `/article/:slug`, `/search?q=` URLs to components.
- **API client** (`api/client.ts`, `api/news.ts`) — the *only* place that knows
  URLs/headers; normalizes errors into `ApiError`.
- **Custom hooks** (`useApiResource`, `useSeoMeta`) — reusable fetch-state and
  `<head>` management.
- **Nginx** — serves built assets, SPA fallback, proxies `/api`, security
  headers, login rate limit.
- **FastAPI** — routing, param validation, auth/CSRF dependencies, JSON
  serialization, HTTP status codes.
- **SQLAlchemy** — session per request, SQL generation, `joinedload` eager
  loading.
- **PostgreSQL** — durable rows, unique slug constraint, indexes, named volume.

---

## 8. Test & Verification Evidence

```powershell
# Backend — expect "Ran 32 tests ... OK"
cd apps\backend
..\..\.venv\Scripts\python.exe -m unittest discover -s tests

# Frontend
cd apps\frontend
npm run lint     # oxlint — 0 warnings/errors
npm run build    # tsc -b && vite build

# Docker
cd E:\Mini-Hacker-News
docker compose config --quiet   # validates compose file
docker compose ps               # all "healthy"
```

Latest results: **32/32 backend tests pass**; lint clean; build succeeds;
all three containers healthy; live API + browser flows verified (Phase 11B).

---

## 9. Live Demo Sequence (presentation-day script)

### First-time setup (only if `.env` doesn't exist)

```powershell
cd E:\Mini-Hacker-News
Copy-Item .env.example .env     # then edit SECRET_KEY / POSTGRES_PASSWORD
docker compose build            # first build downloads base images
docker compose up -d
```

### Normal startup (stack already built — the common case)

```powershell
cd E:\Mini-Hacker-News
docker compose up -d            # starts postgres → migrate → backend → frontend
docker compose ps               # wait for all "healthy" (~10-20 s)
```

### Verify before presenting

```powershell
curl http://localhost:8080/api/v1/health
# → {"status":"ok","database":"connected"}

curl "http://localhost:8080/api/v1/articles/critical-security-vulnerability-puts-enterprise-systems-at-risk" | python -m json.tool | more
# → full ArticleDetail JSON incl. nested "category"
```

Then open in browser:

- `http://localhost:8080/` — homepage
- Click the first article card — Demo A
- Homepage search box, type `malware`, wait a beat — live filter
- `http://localhost:8080/search?q=zzzznomatch` — Demo B empty state

### If something fails

```powershell
docker compose ps                          # which service is unhealthy?
docker compose logs -f backend             # API errors
docker compose logs -f frontend            # nginx/static issues
docker compose logs migrate                # migration errors
```

Common fixes: `docker compose up -d` again (health ordering resolves itself);
check `.env` exists; ensure port `8080` is free (`WEB_PORT` can change it).

### Shutdown (safe — keeps all data)

```powershell
docker compose stop      # stop containers, keep everything
docker compose start     # resume later (migrate re-runs harmlessly)
# or: docker compose down   # remove containers; postgres_data volume is KEPT
# NEVER: docker compose down -v   # deletes the database
```

---

## 10. Known Limitations & Deferred Features

- **SPA SEO:** meta tags are client-side; non-JS crawlers see generic HTML.
  No sitemap yet.
- **No frontend automated tests** — lint + build + manual verification only.
- **In-memory login rate limiter** resets on restart (single-instance OK).
- **RSS ingestion is manual** — no scheduler.
- **HTTPS/domain not configured** — local HTTP only; admin login requires
  `APP_ENV=development` cookie behavior.
- Article `content` can be NULL → excerpt fallback (by design).

None of these block the demo; all are documented in `PROJECT_STATUS.md`.

---

## 11. Demo Risk Checklist

| Risk | Mitigation |
|---|---|
| Docker Desktop not running | Start it first; `docker compose ps` verifies |
| Port 8080 occupied | Set `WEB_PORT=8081` in `.env`, use that URL |
| Containers stopped | `docker compose up -d` (data persists) |
| Demo article missing | 10 published articles exist; any card works — pick whichever is visible |
| Wi-Fi/projector drops localhost | Demo from the machine itself; have `curl` JSON backup ready |
| Login rate-limit 429 during practice | Limits are per-IP 5/min on login only; wait a minute or restart backend |

**Do not** run `docker compose down -v`, delete `.env`, or modify the database
before or during the presentation.
