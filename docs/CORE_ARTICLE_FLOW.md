# Core Article Flow — Technical Documentation

This document traces the two primary user interaction flows in Mini Hacker News
end-to-end: **opening an article** and **searching for articles**. It is written
both as engineering reference and as preparation material for a short project
demonstration. Every claim below was verified against the code and, where noted,
against the running Docker deployment.

---

## A. Project Overview

**What it does:** Mini Hacker News is an independent cybersecurity-news MVP —
a public news site with an admin CMS. Visitors browse published articles by
category, search, and read full article pages; an admin creates/edits articles
and manages RSS sources. It is an original project inspired by (not a clone of)
the Hacker News layout.

**Core purpose of this demonstration:** prove the complete data path works —
PostgreSQL → SQLAlchemy → FastAPI → Nginx → React → browser — for the two most
common visitor actions.

**Technology stack:**

| Layer | Technology |
|---|---|
| Database | PostgreSQL 16 (Docker, named volume) |
| ORM | SQLAlchemy 2.x + Alembic migrations |
| API | FastAPI (Python 3.14), Pydantic v2 schemas |
| Proxy/edge | Nginx (serves built SPA, proxies `/api`) |
| Frontend | React 19 + TypeScript + Vite, React Router |
| Auth | Argon2 password hashing, HS256 JWT in HttpOnly cookie |
| Tests | Python `unittest` (ASGI in-process), oxlint + `tsc` |

**Scope of this demo:** public read paths only (article view + search). Admin,
RSS ingestion, and auth hardening exist but are secondary for this walkthrough.

---

## B. Overall Architecture

```mermaid
flowchart LR
    User([Visitor]) -->|HTTP| Nginx[Nginx :80<br/>static SPA + /api proxy]
    Nginx -->|GET /api/v1/*| FastAPI[FastAPI :8000]
    Nginx -->|GET /* | SPA[React SPA assets]
    FastAPI -->|SQL via Session| SA[SQLAlchemy ORM]
    SA --> PG[(PostgreSQL 16)]
    PG -->|rows| SA
    SA -->|ORM objects| FastAPI
    FastAPI -->|JSON| Nginx
    Nginx -->|JSON / HTML| User
```

Request path: browser → nginx → FastAPI → SQLAlchemy → PostgreSQL.
Response path reverses it. In local dev, nginx is replaced by the Vite dev
server proxy (`vite.config.ts`) forwarding `/api` to a local uvicorn.

---

## C. Scenario 1 — Article Click Pipeline

### Step-by-step (verified implementation)

1. **User opens homepage** → `GET /` → nginx serves `index.html` + hashed JS
   bundle → `App.tsx` mounts `BrowserRouter` → `HomePage` renders.
2. **Homepage loads articles** → `HomePage.tsx:29-39` calls
   `useApiResource(fetchArticles({page, pageSize:4, ...}))` →
   `GET /api/v1/articles?page=1&page_size=4` → `ArticleListResponse` JSON.
3. **User clicks an `ArticleCard`** → `ArticleCard.tsx:11-12` renders
   `<Link to={/article/${article.slug}}>`.
4. **React Router navigates** → `App.tsx:20`
   `<Route path="/article/:slug" element={<ArticlePage />}>`; slug extracted by
   `useParams()` in `ArticlePage.tsx:15`. Nginx needs no rule — the SPA
   fallback (`try_files $uri $uri/ /index.html`, `nginx.conf:56-59`) serves
   `index.html` for any non-asset path.
5. **ArticlePage requests data** → `ArticlePage.tsx:17-26` calls
   `useApiResource((signal) => fetchArticleBySlug(slug, signal), [slug])`.
6. **API module** → `news.ts:37-45` `fetchArticleBySlug` builds
   `/api/v1/articles/${encodeURIComponent(slug)}` and delegates to
   `apiRequest` in `client.ts:19-56` (fetch + JSON + `ApiError`).
7. **Transport** → relative URL means same-origin: through nginx
   `location /api/` (`nginx.conf:38-46`) in production, or the Vite proxy in
   dev. Nginx adds `X-Real-IP`, `X-Forwarded-For`, `Host` headers.
8. **FastAPI** → `articles.py:74-90` `get_article(slug, db)`.
9. **Query** → `articles.py:78-83`:
   `select(Article).options(joinedload(Article.category)).where(
   Article.slug == slug, Article.status == "published")`
   — one query, category eager-loaded, drafts excluded at SQL level.
10. **PostgreSQL** returns the `articles` row + joined `categories` row.
11. **Serialization** → `ArticleDetail.model_validate(article)`
    (`schemas/article.py:25-28`); missing/draft slug → `404 "Article not found"`.
12. **JSON response** → e.g. verified live:
    `{"id":1,"title":"Critical security vulnerability...","slug":"...",
    "excerpt":"...","category":{"id":2,"name":"Vulnerabilities",...},
    "content":null,...}`
13. **Frontend state** → `useApiResource.ts:42-62` resolves the promise,
    stores `{key, nonce, data, error}`; stale responses are discarded via the
    key/nonce guard (`:69-73`).
14. **Render** → `ArticlePage.tsx:97-130`: icon/theme art, category name,
    relative time (`formatRelativeTime`, `news.ts:61-86`), `<h1>` title,
    `MarkdownContent` for `content` (falls back to `excerpt` when null —
    article id=1 has `content=NULL`), author + read time footer.
15. **States**: loading → `LoadingState` (`:42-57`); error → `EmptyState`
    (`:59-77`); 404 is swallowed by `onError` returning `true` (`:23-25`)
    producing the "Article not found" empty state (`:79-95`).
16. **SEO side-effect** → `useSeoMeta` (`ArticlePage.tsx:32-40`) updates
    `document.title`, meta description, OG/Twitter tags on mount.

### Sequence diagram

```mermaid
sequenceDiagram
    actor U as Visitor
    participant C as ArticleCard (Link)
    participant R as React Router
    participant P as ArticlePage
    participant H as useApiResource
    participant A as apiRequest/client.ts
    participant N as Nginx / Vite proxy
    participant F as FastAPI get_article
    participant S as SQLAlchemy
    participant D as PostgreSQL

    U->>C: click article card
    C->>R: navigate /article/:slug
    R->>P: render with useParams slug
    P->>H: fetchArticleBySlug(slug, signal)
    H->>A: GET /api/v1/articles/:slug
    A->>N: fetch (same-origin)
    N->>F: proxy + X-Real-IP/XFF/Host
    F->>S: select Article joinedload category<br/>WHERE slug=? AND status='published'
    S->>D: SELECT articles JOIN categories
    D-->>S: row(s)
    S-->>F: Article ORM object
    F-->>N: 200 ArticleDetail JSON (404 if draft/missing)
    N-->>A: JSON
    A-->>H: typed ArticleDetail
    H->>P: setResult → rerender
    P->>U: title, MarkdownContent/excerpt, meta, footer
```

---

## D. Scenario 2 — Search Pipeline

Search exists in **two entry points sharing one endpoint**:

- **Homepage live filter:** typing in the hero search box
  (`HomePage.tsx:184-208`) updates `search` → a 350 ms `setTimeout` debounce
  (`HomePage.tsx:54-57`) copies it to `debouncedSearch` → the articles
  `useApiResource` refetches with `q` (`HomePage.tsx:29-39`). Pressing Enter
  navigates to `/search?q=...` (`HomePage.tsx:191-195`).
- **Search page:** `SearchPage.tsx` reads `?q=` via `useSearchParams`
  (`:12-13`) and fetches `fetchArticles({q, pageSize:50})` (`:15-22`) — no
  debounce needed since the query arrives complete via URL.

### Step-by-step (verified implementation)

1. User types → `onChange` → `changeSearch` sets `search`, resets `page=1`.
2. Debounce: 350 ms timer → `setDebouncedSearch(search)`; cleanup cancels
   stale timers (`HomePage.tsx:54-57`). Three fast keystrokes = one request.
3. `useApiResource` deps `[page, debouncedSearch.trim()]` change → effect
   aborts any in-flight request (`AbortController`, `useApiResource.ts:39,64`)
   and calls `fetchArticles({q: debouncedSearch.trim() || undefined})`.
4. `news.ts:9-35` `fetchArticles` builds `?page=&page_size=&q=` via
   `URLSearchParams` (q trimmed, omitted when empty) → `apiRequest`.
5. Transport identical to Scenario 1 (nginx `/api/` or Vite proxy).
6. FastAPI: `articles.py:16-71` `list_articles` — `Query` params validated
   (`page>=1`, `1<=page_size<=50`, `q` 1–200 chars).
7. Query: `filters = [Article.status == "published"]` plus, when `q` is
   non-blank, `or_(title.ilike('%q%'), excerpt.ilike('%q%'))`
   (`articles.py:26-33`). Count query → pagination math →
   `joinedload(category)` list ordered `published_at DESC, id DESC`
   (`:35-47`). Featured article only fetched on unfiltered page 1 (`:49-60`).
8. PostgreSQL returns matching published rows only — drafts never match.
9. `ArticleListResponse` JSON: `{items, total, page, page_size, total_pages,
   featured}`.
10. Frontend: `useApiResource` stores result; `SearchPage` renders
    `results.map(ArticleCard)` (`:64-69`), `LoadingState` while fetching
    (`:51-55`), `EmptyState` "No stories found" when `results.length === 0`
    (`:70-81`), error `EmptyState` on failure (`:56-63`). Homepage applies the
    same list plus featured-dedup (`HomePage.tsx:43-48`).

### Sequence diagram

```mermaid
sequenceDiagram
    actor U as Visitor
    participant I as Search input (HomePage)
    participant D as debounce (350ms)
    participant H as useApiResource
    participant A as fetchArticles/apiRequest
    participant N as Nginx / Vite proxy
    participant F as FastAPI list_articles
    participant S as SQLAlchemy
    participant DB as PostgreSQL
    participant P as SearchPage / HomePage

    U->>I: type "malware"
    I->>D: onChange → setSearch
    Note over D: 350ms timer (cancelled on each keystroke)
    D->>H: deps change → abort previous, refetch
    H->>A: GET /api/v1/articles?page=1&page_size=4&q=malware
    A->>N: fetch
    N->>F: proxy /api/v1/articles?q=...
    F->>S: count + select published WHERE title/excerpt ILIKE '%malware%'
    S->>DB: SELECT ... FROM articles LEFT JOIN categories
    DB-->>S: matching rows
    S-->>F: Article list
    F-->>N: 200 ArticleListResponse {items,total,...}
    N-->>A: JSON
    A-->>H: data
    H->>P: rerender
    P->>U: ArticleCard list or EmptyState
```

---

## E. Layer Responsibilities

| Layer | Responsibility | Receives | Sends | Must NOT do |
|---|---|---|---|---|
| **React frontend** (pages/components) | Render UI, own view state | Typed JSON via hooks | JSX/DOM, user events | Call `fetch` directly or know API URLs |
| **React Router** | URL ↔ component mapping | Location changes | Navigation (`Link`, `useNavigate`) | Fetch data or hold business state |
| **API client** (`api/client.ts`, `api/news.ts`) | Single place for HTTP: URL building, headers, error normalization | Typed params + `AbortSignal` | `fetch` promise of typed JSON | React state, rendering, retries policy |
| **Custom hooks** (`useApiResource`, `useSeoMeta`) | Reusable async-state + DOM side-effects | Request fn, deps | `{data,error,loading,reload}`; meta tags | Know endpoint specifics |
| **Nginx** | Edge: serve static assets, SPA fallback, reverse-proxy `/api`, security headers, login rate limit | Browser HTTP | Static files / proxied requests | Business logic, auth decisions |
| **Vite proxy** (dev only) | Forward `/api` to local backend | Dev-server requests | Proxied HTTP | Anything in production builds |
| **FastAPI** | HTTP concerns: routing, param validation, DI (`get_db`), auth/CSRF deps, status codes, Pydantic serialization | HTTP requests | JSON responses, 4xx/5xx | Complex business rules (those live in `services/`) |
| **SQLAlchemy** | ORM: session lifecycle, SQL generation, relationship loading | Python calls (`select`, `scalar`) | ORM objects | Know about HTTP/JSON |
| **PostgreSQL** | Durable storage, constraints, indexes | SQL | Rows | Know anything above SQL |

---

## F. Local Setup

### Option A — Docker Compose (recommended for the demo)

Mirrors production exactly; no local Python/Node toolchain needed to *view* the app.

```powershell
cd E:\Mini-Hacker-News
Copy-Item .env.example .env   # set SECRET_KEY and POSTGRES_PASSWORD first
docker compose build
docker compose up -d
docker compose ps             # wait for "healthy"
```

- App: <http://localhost:8080> (`WEB_PORT` in `.env` overrides)
- Health: `curl http://localhost:8080/api/v1/health`
- Verify article: open <http://localhost:8080/article/critical-security-vulnerability-puts-enterprise-systems-at-risk>
- Verify search: <http://localhost:8080/search?q=malware>

### Option B — Local development

Uses Docker **only** for PostgreSQL; backend and frontend run natively.

```powershell
cd E:\Mini-Hacker-News
docker compose up -d postgres          # DB only, on 127.0.0.1:5433
# .env already provides DATABASE_URL pointing at it (check .env.example)

# Backend (repo venv, port 8001)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps\backend --port 8001 --reload

# Frontend (new terminal)
cd apps\frontend
npm install
npm run dev                            # http://localhost:5173
```

**Proxy target:** `vite.config.ts` reads `VITE_API_PROXY_TARGET`
(default `http://127.0.0.1:8001` = local uvicorn). To develop the frontend
against the **Docker** stack instead, create `apps/frontend/.env` with:

```
VITE_API_PROXY_TARGET=http://localhost:8080
```

then restart `npm run dev`. See `apps/frontend/.env.example`.

### Which to use for the demo

**Option A.** One command stack, production-like nginx path, zero toolchain
setup, and both scenarios verifiable in a normal browser at `:8080`.

---

## G. Testing and Verification

### Commands

```powershell
# Backend (32 tests)
cd apps\backend
..\..\.venv\Scripts\python.exe -m unittest discover -s tests

# Frontend
cd apps\frontend
npm run lint
npm run build
```

### Latest verified results (Phase 11B)

- Backend: **32/32 tests pass** (includes article detail, draft→404,
  nullable content, category nesting, search filtering, empty results,
  whitespace query).
- Frontend: `npm run lint` clean; `npm run build` succeeds (tsc + vite).
- `docker compose config` valid; all containers healthy.

### Live API checks performed (Docker stack, :8080)

| Check | Result |
|---|---|
| `GET /api/v1/health` | 200 `{"status":"ok","database":"connected"}` |
| `GET /api/v1/articles/<slug>` | 200, full `ArticleDetail` JSON incl. `category` |
| `GET /api/v1/articles?q=malware&page_size=50` | 200, `total:1`, correct slug |
| `GET /api/v1/articles?q=zzzznomatch` | 200, `total:0`, `items:[]` |
| `GET /` `/article/<slug>` `/search?q=malware` | all 200 (SPA served) |

### Browser verification

SPA routes return 200 and the JS bundle builds cleanly; interactive click-
through was verified in earlier phases via browser preview but **was not
re-performed in this phase** (API-level evidence only). Mark interactive
browser verification as *confirmed through code inspection + prior evidence*.

---

## H. Optional Components

| Component | Essential for demo? | Notes |
|---|---|---|
| Public article list/detail/search | **Yes — core** | The two documented scenarios |
| Categories filtering | Nice-to-have | Small addition to list endpoint |
| Admin CMS + auth | No (for read demo) | Required to *create* content; keep — removing it would orphan the data model |
| JWT/cookie/CSRF/CORS/rate-limit hardening | No (for read demo) | Protects admin paths; zero cost to public reads; **preserve — do not weaken** |
| RSS ingestion (`rss_fetcher`, admin RSS UI) | No | Largest subsystem; produces draft articles admin can publish. Deferred feature, not dead weight |
| SEO (`useSeoMeta`, robots.txt) | No | Cheap polish; SPA limitation documented |
| ErrorBoundary | No | Prevents white-screens; cheap insurance |
| Featured article | Nice-to-have | Homepage hero only |

Nothing was removed or disabled. RSS and hardening remain intact.

---

## I. Limitations and Next Steps

- **SPA SEO:** meta tags are client-side only; non-JS crawlers see a generic page.
- **No sitemap** (needs a backend endpoint listing URLs).
- **No frontend automated tests** — verification is lint + build + manual/API checks.
- **`content` may be NULL** — pages fall back to `excerpt` (by design).
- **In-memory rate limiter** resets on restart (documented).
- **Dev proxy** requires `VITE_API_PROXY_TARGET` when using Docker backend.
- Slug renames break old links (no redirect table).

**Next steps (no new features):** commit Phase 11B after approval; optionally
add a frontend unit-test harness; optionally add `sitemap.xml` if SEO becomes
a goal.
