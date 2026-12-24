# DevSecOps Foundation — Implementation Guide

This document explains the CI and security-scanning foundation added to Mini
Hacker News in plain English: what each tool does, why it is here, what the
actual scan results were, and how to use it day to day.

Workflow file: [`.github/workflows/ci-security.yml`](../.github/workflows/ci-security.yml)

---

## 1. What DevSecOps means

**DevSecOps** = DevOps + Security. It means building security checks *into*
the normal development pipeline instead of treating security as a separate,
last-minute activity. Every code change automatically gets tested and scanned
before anyone merges it.

For this project it means: every push to `main` and every pull request runs
the backend tests, frontend checks, dependency vulnerability scans, and a
secret scan — automatically, on GitHub's servers.

## 2. Why we introduced it

The project already had tests and security hardening, but they only ran when
a human remembered to run them locally. DevSecOps makes verification
**automatic and unavoidable**: a broken test or a leaked secret fails the
pipeline before it can reach `main`. It is also a learning demonstration of
standard industry practice (CI + SAST-adjacent scanning) on a real codebase.

## 3. What CI means and how GitHub Actions works

**CI (Continuous Integration)** = every change is automatically built, tested,
and scanned on a clean machine. **GitHub Actions** is GitHub's built-in CI
service: a YAML file in `.github/workflows/` describes jobs; GitHub spins up a
fresh virtual machine, checks out the code, runs the steps, and reports
pass/fail on the commit/PR.

Our workflow triggers on:

- `push` to `main`
- `pull_request` targeting `main`

A `concurrency` group keyed on workflow + git ref cancels stale runs when new
commits are pushed to the same branch/PR (`cancel-in-progress: true`), so
only the latest run matters.

It defines **five separate jobs** (each runs in parallel on its own runner,
each with a 15-minute timeout):

| Job | Purpose |
|---|---|
| `backend-tests` | Install Python deps, run unittest suite |
| `frontend-checks` | `npm ci`, oxlint, production build |
| `python-dependency-scan` | `pip-audit` on `requirements.txt` |
| `node-dependency-scan` | `npm audit` on `package-lock.json` |
| `secret-scan` | Gitleaks over full git history |

## 4. What each tool does

- **GitHub Actions** — the CI engine itself. Jobs are defined in YAML; each
  step is a shell command or a pre-built "action" (reusable automation).
- **pip-audit** — Python tool that compares `apps/backend/requirements.txt`
  against the Python Package Index advisory database and reports packages
  with known CVEs. It is installed *only inside CI* — pinned to version
  `2.10.1` (the version verified locally) — it is not an app dependency and
  never changes `requirements.txt`.
- **npm audit** — Node.js built-in auditor. It reads
  `apps/frontend/package-lock.json`, queries the npm advisory database, and
  exits non-zero when vulnerabilities at or above the chosen severity exist.
- **Gitleaks** — open-source secret scanner. It searches git history and
  working files for patterns that look like credentials (API keys, tokens,
  passwords, private keys). It reports file + line + rule — never the secret
  value itself.

## 5. How backend tests run automatically

Job `backend-tests` (`ci-security.yml`):

1. `actions/checkout` — downloads the repo.
2. `actions/setup-python` — installs **Python 3.14** (same version as the
   Docker image `python:3.14-slim` and local `.venv`) and caches pip downloads.
3. `pip install -r apps/backend/requirements.txt` — installs FastAPI,
   SQLAlchemy, etc.
4. `python -m unittest discover -s tests -v` — runs the suite from
   `apps/backend/`.

> **CI environment variables:** `Settings()` (`app/core/config.py`) validates
> required env vars (`DATABASE_URL`, `SECRET_KEY`) at import time. Local dev
> gets them from the repo-root `.env` (gitignored, absent in CI), so the test
> step sets isolated non-production values:
> `APP_ENV=development`, `DATABASE_URL=sqlite:///:memory:`,
> `SECRET_KEY=ci-only-not-a-production-key`. These are placeholders only —
> every test class overrides `get_db` with its own in-memory SQLite engine,
> so the values are never used for real data, and production secret
> validation (`APP_ENV=production` checks) is untouched.

> **Note:** the suite uses `unittest`, not pytest, and swaps the real database
> for an in-memory SQLite session (`get_db` dependency override in each test
> file). Therefore **no PostgreSQL service is needed in CI** — this is
> deliberate and keeps the pipeline fast and isolated from any real data.

Latest local result (same command CI runs): **32 tests, all passing**.

## 6. How frontend lint and build checks work

Job `frontend-checks`:

1. `actions/setup-node` — installs **Node.js 24** (matches the frontend
   Dockerfile `node:24-alpine`) and caches `~/.npm`.
2. `npm ci` — clean install strictly from `package-lock.json` (fails if the
   lockfile is out of sync with `package.json`).
3. `npm run lint` — runs `oxlint` (fast Rust-based linter).
4. `npm run build` — runs `tsc -b && vite build`: full TypeScript type-check
   plus a production bundle build. This catches type errors that lint misses.

## 7. How pip-audit detects vulnerable Python dependencies

`pip-audit -r apps/backend/requirements.txt` resolves each pinned package,
queries OSV/PyPA advisory data, and prints any known vulnerabilities with
severity and fixed versions. Exit code is non-zero if findings exist → the
CI job fails visibly. It never modifies `requirements.txt`.

**Actual result (run locally, 2026-12-21):** `No known vulnerabilities found`
across all 9 pinned backend packages.

## 8. How npm audit detects vulnerable Node.js dependencies

`npm audit --audit-level=high` audits the entire dependency tree recorded in
`package-lock.json` (including transitive deps) against the GitHub/npm
advisory database. `--audit-level=high` means the job only fails on **high**
or **critical** findings — moderate/low findings are reported but don't block
(appropriate for an MVP; tighten later if desired).

**Actual result (run locally):** `found 0 vulnerabilities`.

## 9. How Gitleaks detects accidentally committed secrets

The `secret-scan` job checks out the repo with `fetch-depth: 0` (full history)
and runs `gitleaks/gitleaks-action`. Gitleaks applies a ruleset of regex
patterns (e.g., `AKIA…` AWS keys, `ghp_…` GitHub tokens, `-----BEGIN PRIVATE
KEY-----`, generic `password = "…"` assignments) to every commit's diff.
Matches are reported as `file:line — rule-id`; secret values are redacted.

Local verification performed with Gitleaks 8.30.1:

- `gitleaks git .` (history scan — same as CI): **4 commits scanned, no leaks**
- `gitleaks dir .` (whole working tree incl. `.venv`, `node_modules`):
  205 raw hits — **all inside `.venv/Lib/site-packages/`** (vendored
  packages' own test fixtures/license data). Zero hits in project source.
  These are false positives from scanning third-party code; CI's git-history
  scan does not flag them because `.venv`/`node_modules` are gitignored.

> `.env` is gitignored and was never committed — confirmed by the clean
> history scan. If Gitleaks ever flags a real credential: **do not paste the
> value anywhere** — note the file/line, revoke/rotate the credential, then
> remove it from history.

## 10. Pipeline flow

```mermaid
flowchart TD
    Push([Push to main / Open PR]) --> GH[GitHub Actions]
    GH --> B[backend-tests<br/>Python 3.14 · pip install · unittest 32 tests]
    GH --> F[frontend-checks<br/>Node 24 · npm ci · oxlint · tsc+vite build]
    GH --> P[python-dependency-scan<br/>pip-audit -r requirements.txt]
    GH --> N[node-dependency-scan<br/>npm audit --audit-level=high]
    GH --> S[secret-scan<br/>Gitleaks full history]
    B --> R{All jobs pass?}
    F --> R
    P --> R
    N --> R
    S --> R
    R -->|yes| Merge([Merge allowed])
    R -->|no| Fail([Red X on commit/PR<br/>click job → read logs → fix])
```

## 11. How to view workflow results

1. Push a commit or open a PR on GitHub.
2. Open the repo → **Actions** tab (top bar).
3. Click the workflow run → each job shows its log; expand failed steps to
   see exact errors.
4. The same status appears as a check on the commit and PR page.

## 12. How to investigate a failed check

- **backend-tests failed** → open the job log, find the `unittest` failure
  trace; reproduce locally with
  `cd apps/backend && ..\..\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
- **frontend-checks failed** → check whether `npm ci` complained about
  lockfile drift (`npm install` locally to regenerate), or read the oxlint /
  `tsc` errors in the log.
- **python-dependency-scan failed** → the log lists vulnerable packages +
  fixed versions. Do **not** auto-upgrade blindly; check compatibility,
  then bump `requirements.txt` deliberately in a normal change.
- **node-dependency-scan failed** → `npm audit` output lists the advisory;
  run `npm audit` locally for details. `npm audit fix` may be used only after
  reviewing what it changes.
- **secret-scan failed** → the log shows `file:line` and the rule id (never
  the secret). Rotate the credential first, then clean history if needed.

## 13. Actual local verification results (2026-12-21)

| Check | Command | Result |
|---|---|---|
| Backend tests | `python -m unittest discover -s tests` (apps/backend) | **32/32 pass** |
| Frontend lint | `npm run lint` | clean (0 warnings/errors) |
| Frontend build | `npm run build` | success (`tsc -b && vite build`) |
| pip-audit | `pip-audit -r requirements.txt` | **0 vulnerabilities** |
| npm audit | `npm audit --audit-level=high` | **0 vulnerabilities** |
| Gitleaks (git history) | `gitleaks git .` | **0 leaks** (4 commits) |
| Workflow YAML | parsed with PyYAML | valid; 5 jobs; `contents: read` only |

**GitHub Actions status:** run `51319104872` executed on GitHub — 4 of 5 jobs
passed; `backend-tests` initially failed because `Settings()` requires
`DATABASE_URL`/`SECRET_KEY` at import time and CI has no `.env`. Fixed in
Phase 12B by adding isolated test env vars to the job (see §5). Remote
re-verification pending the next push — do not assume green until the
Actions tab shows a successful `backend-tests` run.

## 14. Known limitations & future improvements

- **No Postgres service in CI** — intentional (tests use SQLite override);
  it means CI does not exercise the real `postgresql+psycopg` dialect. A
  future phase could add a `services: postgres` job for integration tests.
- **No coverage measurement** — tests pass/fail only; `coverage` could be
  added later.
- **npm audit threshold is high** — moderate/low findings won't fail the
  build; revisit as the dependency tree ages.
- **Gitleaks has no custom config** — default ruleset only; a
  `.gitleaks.toml` could allowlist known-safe patterns (e.g., `.env.example`
  placeholders) if noise appears.
- **Actions pinned by SHA** — secure, but SHA comments (`# v4`) must be kept
  accurate when bumping.
- **No deployment job** — by design; this phase adds verification only.
- Suggested next phase: frontend unit-test harness (vitest) so the CI
  frontend job gains real test coverage beyond lint+build.
