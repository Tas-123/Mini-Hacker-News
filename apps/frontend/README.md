# Mini Hacker News — Frontend

React single-page application for the public news site and the admin CMS,
served in production by Nginx and backed by the FastAPI API under `/api/v1`.

## Stack

- **React 19 + TypeScript** — UI and routing state
- **Vite 8** — dev server and production bundler (`tsc -b && vite build`)
- **React Router 7** — client-side routes
- **react-markdown 10** — safe rendering of article bodies
- **oxlint** — fast linting (`npm run lint`)

Exact versions: `package.json` / `package-lock.json`.

## Directory structure

```text
src/
├── api/
│   ├── client.ts        # shared apiRequest + ApiError — the ONLY HTTP layer
│   ├── news.ts          # public article/category endpoints + formatRelativeTime
│   ├── admin.ts         # admin article/category endpoints
│   ├── auth.ts          # admin login / logout / current user
│   └── rss.ts           # admin RSS source/item endpoints
├── components/
│   ├── ui/              # presentational: ArticleCard, EmptyState,
│   │                    # LoadingState, MarkdownContent, Pagination
│   ├── admin/           # ArticleForm, CategoryManager, RssManager
│   ├── auth/            # RequireAdmin route guard
│   ├── error/           # ErrorBoundary (app-level, resets on navigation)
│   └── layout/          # Header, Footer
├── hooks/
│   ├── useApiResource.ts  # fetch + loading/error/abort/stale-request handling
│   └── useSeoMeta.ts      # document title / OG / Twitter / canonical
├── data/trending.ts     # static "Trending now" sidebar data
├── pages/               # Home, Article, Category, Search, AdminLogin,
│                        # Admin, NotFound
├── types/api.ts         # shared API DTO types
└── App.tsx / App.css / index.css / main.tsx
```

## Responsibilities

- `api/` owns all HTTP concerns — JSON parsing, credentials, abort signals,
  and normalized `ApiError` failures. Components never call `fetch` directly.
- `components/ui/` stays presentational; `components/admin/` holds CMS forms.
- `hooks/` holds reusable data-fetching and SEO logic.
- `pages/` compose routes and layout; routing lives in `App.tsx`.

## Routes

`/` · `/article/:slug` · `/category/:slug` · `/search?q=...` ·
`/admin/login` · `/admin` (guarded by `RequireAdmin`) · `*` → NotFound.

## Backend integration & environment

All requests go through `apiRequest` in `api/client.ts` to `/api/v1/*`.

- **Dev:** `vite.config.ts` proxies `/api` to `VITE_API_PROXY_TARGET`
  (default `http://127.0.0.1:8001` — a locally-run uvicorn backend). To develop
  against the Docker stack, create `.env` with
  `VITE_API_PROXY_TARGET=http://localhost:8080` (see `.env.example`).
- **Production:** no env vars needed — Nginx (`nginx.conf`) serves `dist/`
  static files and proxies `/api/` to the `backend` container, including a
  stricter rate limit on `/api/v1/auth/login`.

## Development commands (Windows CMD)

```bat
cd /d E:\Mini-Hacker-News\apps\frontend

npm install         :: first-time setup (or npm ci for lockfile-exact)
npm run dev         :: dev server on http://localhost:5173
npm run lint        :: oxlint
npm run build       :: tsc -b && vite build → dist/
npm run preview     :: serve the production build locally
```

Backend tests and full-stack commands live in the
[root README](../../README.md#tests-build--lint).

## Docker deployment

Multi-stage `Dockerfile`: `node:24-alpine` runs `npm ci` + `npm run build`,
then `nginx:1.27-alpine` serves `dist/` with the SPA fallback and `/api`
proxy. `.dockerignore` excludes `node_modules`, `dist`, `.env*`, and `backup/`.

## Documentation

- [Root README](../../README.md) — full stack, Docker Compose, tests, DevSecOps CI
- [`docs/CORE_ARTICLE_FLOW.md`](../../docs/CORE_ARTICLE_FLOW.md) — end-to-end
  request/response traces for article click and search
- [`docs/PROJECT_STATUS.md`](../../docs/PROJECT_STATUS.md) — phase history and
  verification evidence
