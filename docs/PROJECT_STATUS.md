# Mini Hacker News — Project Status

**Last Updated:** 2026-12-23  
**Current Phase:** Phase 12B — CI Stabilization (**Implemented, Awaiting Approval**)  
**Next Milestone:** Commit 12B CI fix + docs (awaiting owner approval); presentation files still pending separately

---

## Architecture & Environment Summary
- **Frontend:** React 19, TypeScript, Vite (`apps/frontend`, dev port `5173`, `/api` proxy → `VITE_API_PROXY_TARGET`, default `http://127.0.0.1:8001`)
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.x (synchronous), Alembic, Uvicorn (`apps/backend`, Python `3.14.11` in `.venv`)
- **Database:** PostgreSQL 16 Alpine via Docker Compose (`mini-hacker-news-postgres` on `127.0.0.1:5433->5432`)
- **Git / GitHub:** `main` branch connected to `https://github.com/Tas-123/Mini-Hacker-News.git` (initial commit `57074582e783fcba092918195bdcb6a4a72fe1f0`; Phase 3–6 changes currently uncommitted locally per workflow rules)

---

## Completed Phases

### Frontend Phases 1–4 & GitHub Setup
- Restored UTF-8 symbols and fixed `.article-card` / `.featured-article` link styling in `HomePage.tsx` and `App.css`.
- Migrated `Header.tsx` and `Footer.tsx` to React Router `<Link>` and added `useLocation` hash-scroll handling in `HomePage.tsx`.
- Unified subpage `.site-shell` layout, `.back-link`, heading typography (`h1`/`h2`), `.featured-article > .article-art`, and `.empty-state` button links across `ArticlePage.tsx`, `CategoryPage.tsx`, `SearchPage.tsx`, and `NotFoundPage.tsx`.
- Configured root `.gitignore` and pushed initial commit to `origin/main`.

### Backend Phases 2–4
- Configured `docker-compose.yml`, `.env.example`, and local `.env` for PostgreSQL 16 Alpine on `127.0.0.1:5433`.
- Created SQLAlchemy 2.x models (`User`, `Category`, `Article`, `RSSSource`, `RSSItem`), initialized Alembic, and applied migration `533f5815c88a`.
- Created idempotent seed script `apps/backend/app/db/seed.py` (6 categories, 8 published articles).
- Implemented public API endpoints: `GET /api/v1/health`, `GET /api/v1/articles`, `GET /api/v1/articles/{slug}`, `GET /api/v1/categories`, `GET /api/v1/categories/{slug}`.

### Phase 5 — React Frontend–Backend API Integration
- Added `server.proxy` in `apps/frontend/vite.config.ts` (`/api` → `http://127.0.0.1:8001`).
- Created `apps/frontend/src/types/api.ts` and `apps/frontend/src/api/news.ts`.
- Connected `HomePage.tsx`, `ArticlePage.tsx`, `CategoryPage.tsx`, and `SearchPage.tsx` to backend APIs while preserving existing design and static `trending` sidebar.

### Phase 6 — Admin Authentication & Authorization
#### Security Decisions
- **Password Hashing:** Argon2 via `pwdlib[argon2]` (`PasswordHash.recommended()`).
- **JWT Sessions:** `PyJWT` (`HS256`, configurable `ACCESS_TOKEN_EXPIRE_MINUTES`, default 60m) stored exclusively in an `HttpOnly`, `SameSite=Lax`, `Path=/api` cookie (`mhn_access_token`); `Secure=True` in `production`. Never stored in `localStorage` or `sessionStorage`.
- **Database Verification:** `get_current_user` and `require_admin` re-query PostgreSQL on every request to verify `user.is_active` and `user.role == "admin"`.
- **Generic Auth Errors & Rate Limiting:** Invalid/inactive logins return generic `401 Invalid credentials`; `LoginRateLimiter` enforces a 5-attempts/60s sliding window per client IP (`429`).
- **CSRF Protection:** `verify_csrf_origin` validates `Origin` (or `Referer` origin) against `CORS_ORIGINS` on cookie-authenticated state-changing requests (`POST /api/v1/auth/logout`).
- **Production Secret Validation:** `Settings.validate_security_settings` rejects missing, `< 32`-char, or placeholder `SECRET_KEY` values when `APP_ENV=production`.
- **Logout Cookie Clearing:** `delete_cookie` uses matching `path="/api"`, `httponly=True`, `samesite`, and `secure` attributes.

#### Files Created / Modified in Phase 6
- `apps/backend/app/core/config.py` (modified)
- `apps/backend/app/core/security.py` (created)
- `apps/backend/app/schemas/auth.py` (created)
- `apps/backend/app/api/deps.py` (created)
- `apps/backend/app/api/v1/auth.py` (created)
- `apps/backend/app/main.py` (modified)
- `apps/backend/app/db/create_admin.py` (created — reads `ADMIN_EMAIL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD` from env or interactive prompt; no hardcoded credentials)
- `apps/backend/tests/test_auth_api.py` (created)
- `apps/frontend/src/types/api.ts` (modified)
- `apps/frontend/src/api/auth.ts` (created)
- `apps/frontend/src/components/auth/RequireAdmin.tsx` (created)
- `apps/frontend/src/pages/AdminLoginPage.tsx` (created)
- `apps/frontend/src/pages/AdminPage.tsx` (created)
- `apps/frontend/src/App.tsx` (modified)
- `apps/frontend/src/App.css` (modified — added `.admin-card` / `.admin-form` styles)

### Phase 7 — Admin Editorial & Category Management
#### Business Rules & Security Decisions
- **Admin Authorization & CSRF:** All `/api/v1/admin/*` endpoints enforce `Depends(require_admin)`; all `POST`/`PATCH`/`DELETE` endpoints also enforce `Depends(verify_csrf_origin)`.
- **Single-Featured Exclusivity:** Setting `is_featured=True` on an article atomically unfeatures any previously featured article within the same database transaction.
- **Publish / Unpublish Timestamps:** Creating or updating an article to `status="published"` sets `published_at` (UTC); unpublishing (`status="draft"`) clears `published_at = None`, and public APIs strictly filter `status == "published"`.
- **Conflict & Safe Deletion Handling:** Duplicate article slugs and category names/slugs return `409 Conflict`. Deleting a category with assigned articles returns `409 Conflict` (`"Cannot delete category while articles are assigned to it"`).
- **Database Decision:** No schema or migration changes were needed; existing `articles` and `categories` tables and `ondelete="RESTRICT"` constraint support all Phase 7 requirements.

#### Admin Endpoints Added
- `GET /api/v1/admin/articles`, `GET /api/v1/admin/articles/{article_id}`, `POST /api/v1/admin/articles`, `PATCH /api/v1/admin/articles/{article_id}`, `DELETE /api/v1/admin/articles/{article_id}`
- `GET /api/v1/admin/categories`, `POST /api/v1/admin/categories`, `PATCH /api/v1/admin/categories/{category_id}`, `DELETE /api/v1/admin/categories/{category_id}`

#### Files Created / Modified in Phase 7
- `apps/backend/app/schemas/admin.py` (created)
- `apps/backend/app/api/v1/admin_articles.py` (created)
- `apps/backend/app/api/v1/admin_categories.py` (created)
- `apps/backend/app/main.py` (modified)
- `apps/backend/tests/test_admin_api.py` (created)
- `apps/frontend/src/types/api.ts` (modified)
- `apps/frontend/src/api/admin.ts` (created)
- `apps/frontend/src/components/admin/ArticleForm.tsx` (created & hardened — explicit category loading/error/empty states and derived default selection)
- `apps/frontend/src/components/admin/CategoryManager.tsx` (created)
- `apps/frontend/src/pages/AdminPage.tsx` (modified & hardened — tracks `categoriesLoaded` and `categoriesError` with retry support)
- `apps/frontend/src/App.css` (modified — added `.admin-*` workspace styles and explicit `<select>` / `<option>` contrast rules)

### Phase 8 — RSS Feed Integration & News Ingestion Pipeline — **APPROVED / COMPLETE**
#### Implementation Summary
Ingests external cybersecurity RSS 2.0/Atom feeds into a local review queue. Admins configure sources, fetch feeds on demand (single or all active), review plain-text excerpts, and convert items into local article **drafts** — nothing is scraped in full or auto-published.
#### Security & Business Rules
- **Admin-Only Access:** All `/api/v1/admin/rss-*` endpoints require `Depends(require_admin)`; all state-changing endpoints (`POST`/`PATCH`/`DELETE`) additionally enforce `Depends(verify_csrf_origin)` (Origin/Referer validation against `CORS_ORIGINS`).
- **SSRF Protection:** `validate_public_http_url` allows only `http`/`https`, rejects localhost/`.local` hostnames and any hostname resolving (via DNS) to non-public IPs. `SafeRedirectHandler` re-validates every redirect hop and caps redirects at 3. Requests use a 10s timeout and a 2 MB response cap.
- **Copyright / No Auto-Publish:** Only feed metadata and plain-text excerpts (HTML stripped, ≤ 320 chars) are stored. Converted articles are created with `status="draft"`, `published_at=NULL`, content limited to a source-reference link — never scraped full articles and never auto-published.
- **Duplicate Prevention:** Items are deduplicated per source by GUID (RSS `<guid>` / Atom `<id>`, falling back to the normalized link), backed by `UniqueConstraint(rss_source_id, guid)`; link collisions within/across fetches are also skipped.
- **Partial-Failure Isolation:** `fetch-all` ingests each active source independently and returns per-source `fetched`/`not_modified`/`error` results without exposing internal exception details.
- **Conditional Requests:** `ETag`/`Last-Modified` are stored per source and sent as `If-None-Match`/`If-Modified-Since`; HTTP 304 short-circuits ingestion.

#### Admin Endpoints Added
- `GET/POST /api/v1/admin/rss-sources`, `PATCH/DELETE /api/v1/admin/rss-sources/{source_id}`
- `POST /api/v1/admin/rss-sources/fetch-all`, `POST /api/v1/admin/rss-sources/{source_id}/fetch`
- `GET /api/v1/admin/rss-items` (pagination, `source_id` filter, `status=all|pending|converted`)
- `POST /api/v1/admin/rss-items/{item_id}/convert` (creates draft article, `409` on re-convert)

#### Files Created / Modified in Phase 8
- `apps/backend/app/schemas/rss.py` (created)
- `apps/backend/app/services/rss_fetcher.py` (created — SSRF validation, safe redirect handling, RSS 2.0/Atom parsing, bounded fetch)
- `apps/backend/app/api/v1/admin_rss.py` (created)
- `apps/backend/app/main.py` (modified — router registration)
- `apps/backend/tests/test_rss_api.py` (created)
- `apps/frontend/src/types/api.ts` (modified — RSS types)
- `apps/frontend/src/api/rss.ts` (created)
- `apps/frontend/src/components/admin/RssManager.tsx` (created)
- `apps/frontend/src/pages/AdminPage.tsx` (modified — RSS Feeds tab)
- `apps/frontend/src/App.css` (modified — admin/RSS styles)

#### Database
- No migration required; existing `rss_sources` / `rss_items` tables (Phase 3) fully support Phase 8.

#### Phase 8 Closure Record (2026-12-17 — APPROVED)
- **Status:** APPROVED / COMPLETE by project owner after API-level and browser-level verification.
- **Test evidence:** Backend `22/22` tests passed; frontend `npm run build` passed (42 modules, 0 TS errors); `npm run lint` — 0 warnings, 0 errors (22 files).
- **Live API verification:** Performed against Uvicorn `127.0.0.1:8002` + PostgreSQL — real feed fetch (50 items), dedup on re-fetch (0 new / 50 skipped), fetch-all partial-failure isolation, review queue filters/pagination, draft conversion (`201`), re-convert (`409`), public API draft exclusion (`404`), unauthenticated (`401`), CSRF (`403`), SSRF rejections (`422`).
- **Browser verification:** Completed via temporary Vite `5174` + temporary Uvicorn `8003` (CORS_ORIGINS env-extended for the test origin only). Confirmed: admin login, RSS Feeds tab, source listing, review queue, per-source Fetch ("Fetched 50 items (0 new, 50 skipped)"), draft article visible in admin list, no frontend errors.
- **Existing test data (intentional, retained):** RSS source ID `1` ("The Hacker News (verify)", `https://feeds.feedburner.com/TheHackersNews`), 50 `rss_items`, draft article ID `10`.
- **Temporary accounts:** The `rssverify` test admin account was deleted after verification; the original admin account is unchanged.
- **Git:** No commit or push was performed; all Phase 3–8 work remains uncommitted locally per workflow rules.
- **Remaining environment limitation:** `apps/frontend/vite.config.ts` still proxies `/api` → `http://127.0.0.1:8001`, and port `8001` still runs the pre-Phase-8 backend (no RSS routes). Browser use of the RSS tab via the normal `localhost:5173` setup requires restarting the backend on port `8001` with current code (or an approved permanent port/proxy change). This was deliberately left unchanged pending owner approval. **Note:** the Phase 9 containerized stack on `http://localhost:8080` runs the full current codebase and does not have this limitation.

### Phase 9 — Production Deployment & Release Readiness
#### Architecture
- `docker-compose.yml` extended (postgres service **unchanged**) with three new services:
  - `migrate` — one-shot `alembic upgrade head`, runs after postgres healthy, before backend.
  - `backend` — FastAPI/Uvicorn on container port `8000` (no host port), waits for `migrate` completion, HTTP healthcheck on `/api/v1/health`.
  - `frontend` — multi-stage build (`node:24-alpine` → `npm run build` → `nginx:1.27-alpine`), host port `${WEB_PORT:-8080}:80`, waits for backend healthy.
- `apps/frontend/nginx.conf` — SPA fallback (`try_files … /index.html`), `/api/` reverse proxy to `backend:8000` with `Host`/`X-Real-IP`/`X-Forwarded-For`/`X-Forwarded-Proto`, 30-day immutable caching for `/assets/`, `no-cache` for HTML, security headers (nosniff, DENY frame, referrer/permissions policy).
- Backend container connects via service DNS (`postgres:5432`); host `DATABASE_URL` (`127.0.0.1:5433`) remains for local dev only. Compose appends `http://localhost:${WEB_PORT}`/`127.0.0.1` to `CORS_ORIGINS` so CSRF origin checks pass on the deployed origin.
- `APP_ENV` stays `development` for local HTTP (Secure cookies require HTTPS — documented); `production` enforces strong `SECRET_KEY`.

#### Files Created / Modified in Phase 9
- `apps/backend/Dockerfile`, `apps/backend/.dockerignore` (created)
- `apps/backend/app/core/config.py` (modified — guard `parents[4]` index so settings load inside containers at `/app/app/core/config.py`; no behavior change in repo layout)
- `apps/frontend/Dockerfile`, `apps/frontend/.dockerignore`, `apps/frontend/nginx.conf` (created)
- `docker-compose.yml` (modified — added migrate/backend/frontend)
- `.env.example` (modified — documented `WEB_PORT`, container vs host `DATABASE_URL`, production cookie notes)
- `docs/DEPLOYMENT.md` (created — full deployment runbook)

#### Verification Evidence (Phase 9)
- **Regression:** backend `22/22` tests passed (5.1s); frontend `npm run build` passed; `npm run lint` clean; `docker compose config` valid.
- **Docker build:** `python:3.14-slim`, `node:24-alpine`, `nginx:1.27-alpine` images built successfully (first attempt failed on full C: drive — environmental, resolved by owner freeing space).
- **Stack health:** `docker compose ps` — postgres/backend/frontend all `healthy`; `migrate` exited `0` (alembic no-op, DB already at head).
- **Data preservation:** counts identical before/after — users=1, categories=6, articles=10, rss_sources=1, rss_items=50.
- **Live checks via `http://localhost:8080` (nginx):** homepage/`/article/:slug`/`/category/:slug`/`/search`/`/admin` SPA routes all `200`; `/api/v1/health` → `{"status":"ok","database":"connected"}`; admin login `200` (cookie session persists); admin articles total=10; RSS sources list; review queue 49 pending/1 converted; RSS fetch → `50 fetched, 0 new, 50 skipped` (dedup); unauthenticated admin → `401`; POST without/with bad Origin → `403`; re-convert → `409`; draft article slug → public `404`, not in public listing.
- **Browser verification (nginx deployment):** login page → sign-in → `/admin` dashboard → RSS Feeds tab renders source + review queue; no frontend errors.
- **Cleanup:** temporary `rssverify` admin deleted after verification; test source ID 1 and draft article ID 10 retained.

#### Known Limitations
- Local deployment is **plain HTTP**; `APP_ENV=production` + HTTPS termination required for `Secure` cookies and production secret enforcement (see `docs/DEPLOYMENT.md`).
- Backend container has no host port — API is only reachable through nginx (by design).
- Dev environment unchanged: Vite `5173` → `127.0.0.1:8001` still points at the older backend process (Phase 8 port caveat still applies to the dev workflow only).

### Phase 10A — Frontend Foundation Refactoring — **APPROVED / COMPLETE** (approved 2026-12-17; independent read-only audit found no critical/high issues)
#### Objectives Completed
- Dead-code cleanup: removed unused mock data, template assets, and backup file; relocated live `trending` data.
- `index.html` branding: title `Mini Hacker News` + meta description added.
- Shared API client (`api/client.ts`) with centralized `ApiError`, JSON parsing, 204/empty-body handling, credentials/signal/header support; all 4 endpoint modules (`news`, `admin`, `auth`, `rss`) migrated — endpoint URLs, payloads, DTOs, `credentials: "include"`, and CSRF behavior unchanged.
- Shared UI components (`components/ui/`): `ArticleCard`, `EmptyState`, `LoadingState`, `Pagination` — adopted across public pages and admin components.
- Generic `hooks/useApiResource.ts` (typed generics, AbortController, stale-key protection, reload, `enabled`/`fallbackError`/`onError` options) adopted in `HomePage`, `SearchPage`, `CategoryPage`, `ArticlePage`, `RequireAdmin`.

#### New Files
- `apps/frontend/src/api/client.ts`
- `apps/frontend/src/components/ui/ArticleCard.tsx`, `EmptyState.tsx`, `LoadingState.tsx`, `Pagination.tsx`
- `apps/frontend/src/hooks/useApiResource.ts`
- `apps/frontend/src/data/trending.ts`

#### Modified Files
- `apps/frontend/index.html` (title + meta description)
- `apps/frontend/src/api/{news,admin,auth,rss}.ts` (delegate to `client.ts`; identical endpoints/behavior)
- `apps/frontend/src/pages/{HomePage,SearchPage,CategoryPage,ArticlePage,AdminPage}.tsx`
- `apps/frontend/src/components/auth/RequireAdmin.tsx`
- `apps/frontend/src/components/admin/{CategoryManager,RssManager}.tsx` (EmptyState/Pagination adoption only)

#### Removed Files (verified unused via repo-wide reference search)
- `src/data/articles.ts` — `articles`/`categories` exports had zero importers; only `trending` was used (moved to `data/trending.ts`).
- `src/assets/{react.svg,vite.svg,hero.png}` — Vite template leftovers, zero references.
- `public/icons.svg` — zero references in `src/` or `index.html` (only `/favicon.svg` is referenced).
- `src/pages/HomePage.tsx.bak` — git-ignored obsolete backup.

#### Architecture Decisions
- `useApiResource` was **not** adopted in `AdminPage`/`RssManager`: their fetches are mutation-driven (`await loadArticles()`/`loadCategories()` after create/update/delete) and need awaitable imperative reloads plus a `categoriesLoaded` flag — a different pattern. They received only presentational component adoption.
- 404 handling preserved via hook `onError` returning `true` for `ApiError.status === 404`, keeping the "not found" UI branches identical.
- Pagination extracted (3 genuine duplicates: Home, Admin articles, RSS review queue) as a controlled presentational component; per-page summary text kept via `summary` prop.

#### Verification Evidence (Phase 10A)
- **Frontend build:** `npm run build` (`tsc -b && vite build`) — passed, 48 modules, 0 TS errors.
- **Frontend lint:** `npm run lint` (`oxlint`) — clean, 0 warnings/errors.
- **Frontend tests:** none exist (no test framework installed; none added per phase rules).
- **Backend regression:** `python -m unittest discover -s tests -v` (from `apps/backend`, `.venv`) — **22/22 passed**.
- **Browser verification:** temporary Vite dev instance on `5173` with `/api` proxy temporarily pointed at `http://localhost:8080` (running Phase 9 stack — backend unchanged, so API behavior identical). Verified: homepage renders hero/cards/pagination/sidebar; article detail by slug; search `?q=phishing` → 1 result; `/category/vulnerabilities` lists articles; unknown article slug → "Article not found"; `/admin/login` renders credentials form. `vite.config.ts` restored to `→ 127.0.0.1:8001` afterwards; dev server stopped; `:8080` stack untouched. **Not verified in-browser:** admin dashboard post-login (no credentials used), mobile viewport screenshots, RSS admin tab interactions.

#### Known Limitations / Deferred
- Admin dashboard/RSS tab browser re-verification deferred (requires admin credentials); code paths unchanged except presentational components.
- All Phase 10B+ items remain out of scope: article body rendering, featured dedup, search debounce, SEO/OG/sitemap, error boundary, nginx proxy headers, rate-limiter IP fix, RSS scheduling, etc.

### Phase 10B — Content Experience & SEO Improvements — **IMPLEMENTED & VERIFIED, AWAITING APPROVAL**
#### Objectives Completed
- **WP-A Article rendering:** safe Markdown rendering on the public article page via `react-markdown` (no raw-HTML plugin, default URL sanitization); plain-text/excerpt fallback preserved; scoped `.article-body` styles added; admin content textarea now documents Markdown support.
- **WP-B Featured dedup:** homepage filters the featured article from the "Recent stories" list by article `id`, only when the featured section is actually displayed (page 1, All News, no search) — featured article can never be hidden from search/category contexts.
- **WP-C Search debounce:** homepage search input updates instantly; API request fires 350 ms after the last keystroke via `debouncedSearch` state feeding `useApiResource`; stale responses still cancelled by AbortController + key check.
- **WP-D SEO:** new `useSeoMeta` hook sets document title, meta description, Open Graph (title/description/type/url), Twitter card, and canonical URL from real article data; resets to site defaults on unmount/route change; `public/robots.txt` added (`Allow: /`).
- **WP-E Error Boundary:** class-based `components/error/ErrorBoundary.tsx` wraps `Routes` (keyed by `location.pathname` so navigation resets it); friendly branded fallback with "Try again" + "Back to homepage"; errors logged via `console.error` only.

#### New Files
- `apps/frontend/src/components/ui/MarkdownContent.tsx`
- `apps/frontend/src/components/error/ErrorBoundary.tsx`
- `apps/frontend/src/hooks/useSeoMeta.ts`
- `apps/frontend/public/robots.txt`

#### Modified Files
- `apps/frontend/src/pages/ArticlePage.tsx` (Markdown body + SEO hook)
- `apps/frontend/src/pages/HomePage.tsx` (featured dedup + search debounce)
- `apps/frontend/src/components/admin/ArticleForm.tsx` (Markdown helper note)
- `apps/frontend/src/App.tsx` (ErrorBoundary wiring)
- `apps/frontend/src/App.css` (scoped `.article-body` styles only)
- `apps/frontend/package.json`, `package-lock.json` (react-markdown dependency)

#### Removed Files
- None.

#### Dependencies Added
- `react-markdown@10.1.0` — established, React-19-compatible Markdown renderer; chosen over a custom parser for safety (no `dangerouslySetInnerHTML`, raw HTML escaped by default, `javascript:` URLs stripped by built-in `urlTransform`). No plugins added (GFM tables etc. not required).

#### Security Decisions
- Raw HTML in article content is escaped, never executed (verified: injected `<script>` produced no DOM script element).
- `javascript:` links render with emptied `href` (verified live).
- External `http(s)` links get `target="_blank" rel="noopener noreferrer"`; relative links render normally.
- ErrorBoundary exposes no stack traces; logs only to `console.error`.

#### Verification Evidence (Phase 10B)
- **Frontend build:** `npm run build` (`tsc -b && vite build`) — passed, 0 TS errors.
- **Frontend lint:** `npm run lint` (`oxlint`) — clean.
- **Backend regression:** `python -m unittest discover -s tests` — **22/22 passed**.
- **Browser verification** (temporary Vite `:5173`, `/api` proxy temporarily → `localhost:8080`; restored afterwards; `:8080` stack untouched):
  - Markdown rendering verified via temporary `/dev-test` route (removed after): h1/h2/ul/ol/blockquote/pre/hr/inline+block code render; 4 paragraphs separated; external link `target=_blank rel="noopener noreferrer"`; `javascript:` href emptied; `<script>` not executed.
  - ErrorBoundary verified via temporary throw route (removed after): fallback "Something went wrong" rendered; "Back to homepage" recovered to `/`; normal routes unaffected.
  - SEO verified live: article page sets title `"<article> — Mini Hacker News"`, meta description from excerpt, `og:type=article`, `og:url`, Twitter card, canonical; navigating home resets title and removes OG/canonical; 404 article shows "Article not found" with default metadata.
  - Search debounce verified with fetch instrumentation: 3 keystrokes 120 ms apart produced exactly **1** API call (`q=malware+analysis`); earlier `q=ph`→`q=phishing` sequence confirmed per-change debounce.
  - Homepage, admin login form re-verified rendering.
- **Not verified:** featured-article dedup in-browser (no article currently has `is_featured` — verified by code inspection only); mobile viewport screenshots; admin dashboard post-login; real Markdown content in DB (all current articles have `content=null`, excerpt path exercised instead).

#### Known Limitations / Deferred
- **SPA SEO caveat:** dynamic metadata updates the DOM for browsers, but crawlers/social previews that don't execute JavaScript won't see per-article tags — full SEO requires prerendering or SSR (future phase). `sitemap.xml` intentionally not added: a complete sitemap needs a backend endpoint listing article URLs.
- Featured dedup is frontend-only; if a featured article sits on page 2+, it still appears in that page's list (by design — dedup only applies where the featured section renders).
- Out-of-scope items unchanged: nginx proxy headers, rate-limiter IP fix, RSS scheduling, newsletter, SSR, etc.

### Phase 10C — Security Hardening — **APPROVED**

**Status:** Implementation complete; independent security audit decision **APPROVE WITH MINOR NOTES** (no Critical/High findings; one Low topology-trust residual documented). All approved audit findings resolved.

#### Findings Resolved (from read-only audit)
- **High — rate limiter shared-IP bug:** `_client_key` in `auth.py` now trusts `X-Real-IP` only when the direct peer is a non-loopback private address (the Compose nginx hop); loopback/dev and public peers cannot spoof it. Per-client rate limiting now works behind Nginx.
- **Medium — no edge rate limit:** nginx `limit_req_zone` (5 r/m, burst 3, `nodelay`, 429) applied via exact-match `location = /api/v1/auth/login` only — other API traffic unaffected.
- **Medium — public API docs:** `/docs`, `/redoc`, `/openapi.json` disabled when `APP_ENV=production` via `api_docs_kwargs()`; unchanged in development.
- **Low — login CSRF:** new `verify_request_origin` dependency (shared `_enforce_trusted_origin` logic) applied unconditionally to `/auth/login`; missing/untrusted Origin → 403.
- **Low — CORS breadth:** methods restricted to `GET/POST/PATCH/DELETE/OPTIONS`, headers to `Accept/Content-Type/Authorization`; `cors_origins_list` drops loopback origins when `APP_ENV=production`.
- **Low — nginx hygiene:** `server_tokens off`, explicit `client_max_body_size 1m`. `proxy_read_timeout` left at 60s (no evidence fetch-all exceeds it).

#### Files Changed
- `apps/backend/app/api/v1/auth.py` (`_client_key` trusted-proxy logic; login CSRF dep)
- `apps/backend/app/api/deps.py` (`_enforce_trusted_origin` + `verify_request_origin`)
- `apps/backend/app/main.py` (`api_docs_kwargs`, tightened CORS)
- `apps/backend/app/core/config.py` (production loopback-origin filter)
- `apps/backend/tests/test_auth_api.py` (`call_asgi` auto-Origin for login + `LoginCSRFAndProxyTestCase`, 7 new tests)
- `apps/frontend/nginx.conf` (limit_req zone/location, server_tokens, body size)

#### Verification Evidence (Phase 10C)
- **Backend tests:** `python -m unittest discover -s tests` — **29/29 passed** (22 baseline + 7 new: login missing/bad/trusted Origin, forwarded-IP keying from private peer, loopback spoof rejection, docs gating, prod CORS filter).
- **Frontend:** `npm run build` + `npm run lint` clean; frontend image rebuilt (tsc+vite inside Docker passed).
- **Docker:** `docker compose config` valid; backend+frontend images rebuilt; `docker compose up -d` — all services healthy; postgres container **not** recreated (volume/data untouched).
- **Live checks via `http://localhost:8080`:** `/api/v1/health` → ok; homepage/article 200; login without Origin → **403**; bad Origin → **403**; trusted Origin + bad creds → **401** (CSRF pass, auth fail as expected); repeated logins → **429** after burst (nginx edge limit confirmed); `/docs`/`/openapi.json` not exposed via nginx (SPA fallback; API docs paths return 404 through `/api/` proxy — and are disabled entirely under `APP_ENV=production`).
- **Data preservation:** counts identical before/after — users=1, categories=6, articles=10, rss_sources=1, rss_items=50.

#### Remaining Limitations
- Rate limiter remains **in-memory per process** — resets on restart/redeploy; distributed limiting deferred (documented).
- Trusted-proxy trust relies on the documented Compose network topology (private non-loopback peer = nginx); backend port must stay unpublished — documented in `_client_key` docstring and `docs/DEPLOYMENT.md`.
- Login now requires a trusted Origin/Referer — non-browser API clients must send one.
- No frontend automated test suite (documented limitation).
- Uvicorn `--proxy-headers` intentionally not enabled (backend reads `X-Real-IP` directly; avoids double proxy-header semantics).

#### Next Steps
- ~~Phase 10B and Phase 10C changes remain uncommitted~~ — committed and pushed as `0ca478d` after owner approval.
- Phase 10D scope TBD — candidate items from prior phases: sitemap endpoint, SSR/prerendering for SEO, RSS scheduling, persistent rate limiting.

### Phase 11A — Core Article Flow Audit — **COMPLETE (read-only)**
- Traced one published article (id=1) end-to-end: PostgreSQL → SQLAlchemy → FastAPI → Nginx → React → UI; verified live via psql + curl.
- Assessed local setup, tests, layer responsibilities, and feature complexity; recommended Phase 11B scope (docs + proxy fix + small tests).

### Phase 11B — Core Flows, Documentation & Verification — **IMPLEMENTED & VERIFIED, AWAITING APPROVAL**
#### Decisions
- **Dev proxy mismatch resolved via configuration, not infrastructure:** `vite.config.ts` now reads `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8001` unchanged); `apps/frontend/.env.example` documents pointing it at the Docker stack (`http://localhost:8080`). No compose/Dockerfile changes.
- **Tests added only where coverage was missing:** 3 new backend tests — nullable `content` + nested category serialization, empty search results, whitespace-query ignored. No duplication of existing coverage; no frontend test infra introduced.
- **Documentation centralized:** new `docs/CORE_ARTICLE_FLOW.md` traces both scenarios (article click, search) with Mermaid diagrams, layer responsibilities, exact PowerShell setup commands, and honest verification status. README updated with scenario summaries, doc links, corrected test counts (22→32), and the env-var proxy note.

#### Files Changed
- `apps/frontend/vite.config.ts` (env-configurable proxy target)
- `apps/frontend/.env.example` (new — documents `VITE_API_PROXY_TARGET`)
- `apps/backend/tests/test_public_api.py` (+3 tests)
- `docs/CORE_ARTICLE_FLOW.md` (new — central technical doc)
- `README.md` (scenarios section, doc links, test counts, proxy note)
- `docs/PROJECT_STATUS.md` (this entry)

#### Verification Evidence (Phase 11B)
- **Backend tests:** `python -m unittest discover -s tests` — **32/32 passed** (29 prior + 3 new).
- **Frontend:** `npm run lint` clean; `npm run build` succeeded (tsc + vite, 0 errors).
- **Live API checks (Docker :8080):** article detail 200 with nested category + `content:null`; `?q=malware` → total 1 correct slug; `?q=zzzznomatch` → total 0 empty items; `/`, `/article/<slug>`, `/search?q=malware` all 200.
- **Compose:** `docker compose config` valid; no containers restarted/rebuilt; DB untouched.
- **Not re-verified:** interactive browser click-through this phase (API + prior-phase evidence only); `VITE_API_PROXY_TARGET` path documented but not exercised live.

#### Remaining Limitations / Tasks
- No frontend automated test suite; SPA SEO limitation; no sitemap; in-memory rate limiter — all previously documented.
- Awaiting owner approval before commit/push.

### Presentation Deliverables — **GENERATED, AWAITING APPROVAL**
- `docs/presentation/Mini_Hacker_News_Technical_Presentation.pptx` — **9 slides**, all-native editable shapes/connectors/text (no screenshots): intro, swim-lane architecture (request ↓ / response ↑), article-click sequence (16 messages), **article-click end-to-end connected-block diagram (request row → response row, added per owner request)**, search sequence (16 messages + both outcomes), layer-responsibility table, verified test evidence, live-demo URLs, conclusion.
- `docs/presentation/Mini_Hacker_News_Architecture_and_Flow_Guide.docx` — 13 sections covering overview, architecture, both sequences with request/response explanations, layer table, source-file reference table, test evidence, limitations, talking points; Mermaid source preserved in code blocks.
- `docs/presentation/build_deliverables.py` — generator script (python-pptx + python-docx) for reproducibility.
- `docs/presentation/preview/slide*.png` — renders produced via Aspose.Slides for layout verification.
- `docs/PRESENTATION_DEMO_GUIDE.md` — demo runbook (created earlier this phase).
- Verification: pptx re-opened programmatically (8 slides, all shapes within 13.333×7.5in bounds, 0 text-box overlaps on sequence slides); docx re-opened (13 headings, 6 tables). PowerPoint COM export unavailable on this machine — visual check done via rendered PNGs + geometric checks.
- Tooling note: `python-pptx`, `python-docx`, `aspose.slides` installed into `.venv` (dev-only, not app dependencies).

### Phase 12A — DevSecOps Foundation — **IMPLEMENTED, AWAITING APPROVAL**
- New `.github/workflows/ci-security.yml`: 5 jobs (backend unittest, frontend lint+build, pip-audit, npm audit, Gitleaks) on push/PR to main; `contents: read` only; all actions pinned to commit SHAs.
- Deviation from spec noted honestly: suite is `unittest` (not pytest) → CI runs `python -m unittest discover -s tests -v`; tests use in-memory SQLite so **no Postgres service needed in CI**.
- New `docs/DEVSECOPS_IMPLEMENTATION.md` (beginner guide) + README DevSecOps section.
- Local verification: backend **32/32 pass**; lint clean; build OK; `pip-audit` **0 vulns**; `npm audit --audit-level=high` **0 vulns**; `gitleaks git` **0 leaks** (dir-scan hits all inside `.venv` = vendor false positives).
- Workflow YAML validated locally; **has not run on GitHub yet** — first run occurs on next push/PR.
- **Status update (2026-12-21):** Approved after independent audit (approve-with-minor-notes); audit recommendations applied (pip-audit pinned `==2.10.1`, 15-min job timeouts, concurrency group). Committed+pushed as `26340fc` together with Phase 11B + presentation deliverables; README update pushed separately as `95e0d2d`.
- **GitHub Actions result (run `51319104872`, verified 2026-12-23):** 4 of 5 jobs passed. `backend-tests` failed during module import — `app.core.config` requires `DATABASE_URL` and `SECRET_KEY`, which the CI job does not set (Python 3.14 setup and `pip install -r requirements.txt` both succeeded). The other four jobs (frontend lint+build, pip-audit, npm audit, Gitleaks) passed. **CI fix pending:** provide test-safe env vars (e.g., `DATABASE_URL=sqlite:///:memory:`-compatible value or test settings) in the backend-tests job — deliberately not fixed in this cleanup task.

### Frontend Cleanup Audit & Tidy (2026-12-23) — **COMPLETE, AWAITING COMMIT APPROVAL**
- **Audit finding:** No functional cleanup required — every `src/` file, export, hook, type, and all 113 `App.css` classes verified in use; all API modules route through `apiRequest`; no duplicates or dead code.
- **Git history check:** MVP mock layer (`data/articles.ts`, `assets/hero.png`, `vite.svg`, `react.svg`) fully removed in Phase 10A (`bc71548`); zero dangling references remain.
- **Deployment dependency check:** `public/favicon.svg` + `robots.txt` referenced by `index.html`/nginx; `.dockerignore` already excludes `backup/`, `dist/`, `node_modules/`, `.env*`; CI uses only `package*.json` + `src/`.
- **Action:** deleted `apps/frontend/backup/` (3 gitignored MVP snapshot files — untracked, unreferenced, docker-excluded). Replaced stale Vite-template `apps/frontend/README.md` with a project-specific frontend guide.
- **Post-cleanup verification:** `npm run lint` clean (0 warnings); `npm run build` success (208 modules, ~1.9s); `docker compose config --quiet` valid; all 3 containers healthy (`backend`/`frontend`/`postgres`, up 20h); API checks 200 (`/health` → `{"status":"ok","database":"connected"}`, article detail, `?q=malware` search, `/`); browser-verified homepage render, article detail page, category page, search results + empty state.
- **Limitations:** `apps/frontend/dist/` and `node_modules/` intentionally kept (regenerable/required); `docs/presentation/~$…docx` Word lock file is transient (close Word before `git add -A`).
- **Commit:** `11e1b05` pushed 2026-12-23.

### Phase 12B — CI Stabilization — **IMPLEMENTED, AWAITING APPROVAL**
- **Confirmed root cause:** GitHub Actions run `51529386612` (job `159251821071`) — Python 3.14 setup + `pip install` succeeded, but all 4 test modules failed at import: `Settings()` (`app/core/config.py`) requires `DATABASE_URL` and `SECRET_KEY`; CI checkout has no `.env` (gitignored, local-only). Not a Python 3.14 issue.
- **Fix:** added isolated step-level `env` to the `backend-tests` job in `.github/workflows/ci-security.yml`: `APP_ENV=development`, `DATABASE_URL=sqlite:///:memory:`, `SECRET_KEY=ci-only-not-a-production-key`. No real credentials; every test class already overrides `get_db` with in-memory SQLite, so values are never used for data. Production secret validation untouched; permissions/SHAs/timeouts/concurrency unchanged; Gitleaks clean on the workflow file.
- **Local verification (CI-like env):** `APP_ENV=development DATABASE_URL=sqlite:///:memory: SECRET_KEY=ci-only-not-a-production-key python -m unittest discover -s tests` → **32/32 pass** (5.3s); `Settings()` confirmed resolving env vars; workflow YAML valid.
- **Pending:** remote re-run on next push — do not claim green until Actions shows `backend-tests` passing.
- Docs updated: `docs/DEVSECOPS_IMPLEMENTATION.md` §5 + §13.

---

## Verification Evidence (Phase 6 – Phase 8)
- **Backend Automated Tests** (`E:\Mini-Hacker-News\.venv\Scripts\python.exe -m unittest discover -s tests -v`, run from `apps/backend`):
  - **22 / 22 tests passed in 4.110s** (`test_admin_api.py`: 3; `test_auth_api.py`: 7; `test_public_api.py`: 8; `test_rss_api.py`: 4 — RSS 2.0/Atom parsing, admin+CSRF enforcement, SSRF/DNS/redirect validation, dedup, partial fetch failure, 304 conditional fetch, draft conversion & re-convert 409).
- **Frontend Production Build** (`npm.cmd run build` → `tsc -b && vite build`):
  - Passed (`42 modules transformed`, built in `371ms`, `0` TypeScript errors).
- **Frontend Linter** (`npm.cmd run lint` → `oxlint`):
  - Passed (`0 warnings, 0 errors`; `22 files` checked).
- **Live HTTP Verification** (temporary Uvicorn on `127.0.0.1:8002` against PostgreSQL):
  - `GET /api/v1/health` → `200`
  - `GET /api/v1/articles?page=1&page_size=2` → `200`
  - `GET /api/v1/admin/articles` (unauthenticated) → `401`
  - `GET /api/v1/admin/categories` (unauthenticated) → `401`
- **Phase 8 Live HTTP Verification** (Uvicorn on `127.0.0.1:8002` against PostgreSQL 16; temporary `rssverify` admin created via `create_admin.py` and deleted afterwards):
  - `GET /api/v1/admin/rss-sources` unauthenticated → `401`
  - `POST /api/v1/admin/rss-sources` with `http://localhost:8001/feed.xml` → `422` (SSRF)
  - `POST /api/v1/admin/rss-sources` with `http://169.254.169.254/...` → `422` (link-local IP)
  - `POST /api/v1/admin/rss-sources` (real feed `https://feeds.feedburner.com/TheHackersNews`) → `201`
  - `POST /api/v1/admin/rss-sources/1/fetch` → `200`, `items_fetched=50`, `items_created=50`
  - Repeat fetch → `200`, `items_created=0`, `duplicates_skipped=50` (dedup verified live)
  - `POST /api/v1/admin/rss-sources/fetch-all` → `200`, per-source result summary
  - `GET /api/v1/admin/rss-items?status=pending` → `200`, pagination + `pending_count=49`, `converted_count=1` after conversion
  - `PATCH /api/v1/admin/rss-sources/1` `is_active` toggle → `200` (restored to active)
  - `POST /api/v1/admin/rss-items/1/convert` → `201`, article `status="draft"`, `published_at=null`, source attribution preserved
  - Repeat convert of same item → `409`
  - Draft article slug → public `GET /api/v1/articles/{slug}` → `404`; absent from public listing
  - State-changing POST without `Origin` header → `403` (CSRF)
  - **Browser Verification (completed 2026-12-17):** Since port `8001` runs pre-Phase-8 code and `CORS_ORIGINS` only whitelists `localhost:5173`, a temporary Vite instance was run on `5174` (`--bypass-lock`) proxied to a temporary Uvicorn on `8003` launched with `CORS_ORIGINS` extended to include `5174` (env override only — no file changes). Verified in-browser: admin login (session cookie), RSS Feeds tab loads source "The Hacker News (verify)" (Active, 50 items), review queue shows 49 pending / 1 converted with excerpts, per-source "Fetch" returns "Fetched 50 items (0 new, 50 skipped)", converted draft article #10 appears as DRAFT in the admin article list, public homepage renders normally, no frontend errors. All temporary processes/config were reverted afterwards; `vite.config.ts` proxy remains `→ 8001`.
  - **Port caveat for future sessions:** The owner's Vite dev server on `5173` still proxies `/api` to `8001`, which runs pre-Phase-8 code (no RSS routes). To use the RSS tab in the browser, restart the backend on `8001` with current code (or approve a permanent proxy/port change).
- **Phase 6 Manual Browser Verification (Approved & Passed)**:
  - Admin dashboard (`/admin`) remains accessible after page refresh (`HttpOnly` cookie session persists).
  - Sign out clears the session cookie and redirects to `/admin/login`.
  - Accessing `/admin` after logout redirects to `/admin/login`.

---

## Known Limitations & Remaining Tasks
- **In-Memory Login Rate Limiter (Production Limitation):** `LoginRateLimiter` is in-memory per process and keyed by `request.client.host`. Before multi-worker or reverse-proxy production deployment (e.g., Nginx), enable proxy header forwarding (`--proxy-headers`) and migrate rate limiting to a shared store (e.g., Redis).
- **Phase 7, 8 & 9 Verification:** All completed and passed (see Verification Evidence). Phase 9 adds a fully working containerized deployment at `http://localhost:8080` (`docker compose up -d`). Remaining items: GitHub commit/push (awaiting approval) and future phases (RSS scheduling, public RSS output, HTTPS/VPS).

