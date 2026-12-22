# Project Structure

How the repository is laid out and where new code belongs, following the
roadmap in `REQUIREMENTS.md`.

## Top level

```
verbarium/
├── .github/
│   ├── workflows/      CI: lint, tests, compose smoke tests; documentation site
│   └── dependabot.yml  Weekly dependency updates (uv, npm, Actions, Docker, docs)
├── backend/            FastAPI application (Python 3.13+, uv)
├── frontend/           React application (Vite + TypeScript)
├── docs/               Documentation site (DE + EN) and design decisions
├── deploy/             Production web server configuration (Caddyfile)
├── docker-compose.yml  Development stack: backend, frontend, optional PostgreSQL
├── docker-compose.prod.yml  Production stack: migrate, backend, Caddy, PostgreSQL
├── mkdocs.yml          Documentation site configuration
├── .env.example        All environment variables, documented
├── .env.prod.example   Production configuration template
├── REQUIREMENTS.md     Project context, decisions, roadmap
├── STRUCTURE.md        This file
└── LICENSE             MIT
```

## Backend

```
backend/
├── app/
│   ├── main.py           App factory, middleware, router registration
│   ├── api/
│   │   ├── deps.py       Database session, signed-in user, role checks
│   │   ├── presenters.py Field-level visibility, in one place
│   │   ├── router.py     Central router — feature routers register here
│   │   └── routes/       One module per resource
│   │       ├── health.py GET /health
│   │       ├── setup.py  First-run wizard
│   │       ├── auth.py   Login, logout, own profile and password
│   │       ├── users.py  Account management and password reset, Admin only
│   │       ├── workspace.py Workspace name and content languages (D14)
│   │       ├── domains.py Subject fields: create, rename, delete
│   │       ├── concepts.py Concepts, the term list, adding entries
│   │       └── terms.py  Entries, workflow, assignment, history
│   ├── core/
│   │   ├── config.py     Settings from environment variables
│   │   ├── security.py   Password hashing, session tokens
│   │   ├── throttle.py   Login throttling per address (D22)
│   │   ├── text.py       Search normalisation
│   │   └── languages.py  ISO 639-1 codes, generated
│   ├── db/
│   │   ├── base.py       Declarative base, naming convention, column helpers
│   │   └── session.py    Engine and session factory
│   ├── models/           SQLAlchemy ORM models
│   │   ├── enums.py      Role, status, lifecycle, origin, transition, usage status, grammar
│   │   ├── workspace.py  Workspace settings (singleton), languages
│   │   ├── user.py       Accounts
│   │   ├── concept.py    Concepts, domains, their association
│   │   ├── term.py       Term entries and their designations (D20)
│   │   ├── history.py    Change history, review comments
│   │   └── session.py    Server-side sessions
│   ├── schemas/          Pydantic request/response schemas
│   └── services/         Business logic, import/export, AI providers
├── migrations/           Alembic: env.py plus one file per revision
├── tests/                pytest suite, mirrors the app/ layout
├── alembic.ini
├── Dockerfile
├── pyproject.toml        Dependencies and tooling config
└── uv.lock               Exact dependency versions; image and CI install from it
```

**Where things go as the project grows**

| Concern | Location |
|---|---|
| New endpoint | `app/api/routes/<resource>.py`, registered in `app/api/router.py` |
| Database table | `app/models/<entity>.py` |
| Request/response shape | `app/schemas/<entity>.py` |
| Workflow, import/export, AI provider | `app/services/<topic>/` |
| Configuration, security helpers | `app/core/` |

Routes stay thin: validate input, call a service, return a schema. Business
logic lives in `services/` so it stays testable without HTTP, and reusable
for CLI or background jobs later.

**Routing convention.** `/health` sits at the root so orchestrators can probe
it without knowing the API layout. Everything else is mounted under
`VERBARIUM_API_PREFIX` (default `/api`). Interactive API docs: `/docs`.

### Database and migrations

```bash
cd backend
alembic upgrade head                          # apply
alembic revision --autogenerate -m "message"  # after changing a model
alembic downgrade -1                          # undo the last revision
```

Migrations read the database URL from the application settings, so they always
target whatever `VERBARIUM_DB_BACKEND` points at. Every model must be imported
in `app/models/__init__.py`: autogenerate compares against `Base.metadata`, and
a model that is not imported is a table that silently never gets created.

On SQLite, `migrations/env.py` switches foreign keys off for the duration of a
migration and runs `PRAGMA foreign_key_check` afterwards. SQLite alters a
table by copying it and dropping the original, and with foreign keys on that
drop cascades into every child table — rows in `designations` and
`review_comments` would vanish without an error.

Both backends are first-class, which shapes the schema:

| Concern | Choice | Why |
|---|---|---|
| Enums | String plus check constraint | PostgreSQL native enums need DDL to add a value; SQLite has none |
| JSON | Plain `JSON` | JSONB is a dialect variant that autogenerated migrations cannot render |
| UUIDs | `sa.Uuid` | Native `uuid` on PostgreSQL, 32-character hex on SQLite |
| Timestamps | Python-side defaults | The two disagree on what `CURRENT_TIMESTAMP` returns |
| Constraint names | Explicit naming convention | SQLite rewrites tables to migrate, and cannot address anonymous constraints |
| Foreign keys | `PRAGMA foreign_keys=ON` per SQLite connection | Otherwise SQLite ignores them entirely and the backends diverge |

Tests run against whichever backend is configured. On PostgreSQL they use a
separate `<database>_test` database, created on first use — the suite drops and
recreates every table, so it must never touch a working database.

One difference bites outside the schema too: SQLite has no timezone type and
returns naive datetimes. Timestamps are therefore normalised on the way out
(`UtcDatetime` in `app/schemas/common.py`) and before any comparison
(`ensure_utc` in `app/db/base.py`).

## Authentication

Local accounts, no self-registration. → D15

| Piece | Where |
|---|---|
| Argon2id hashing, session tokens | `app/core/security.py` |
| Login, sessions, password change | `app/services/auth.py` |
| Signed-in user, role checks | `app/api/deps.py` |
| First-run wizard | `app/services/setup.py` |
| Accounts, password reset by an admin | `app/services/users.py` |
| Workspace name, content languages | `app/services/workspace.py` |

The token in the cookie is 256 bits of randomness; only its SHA-256 is stored,
so a leaked database yields no usable sessions. The cookie is HTTP-only and
`SameSite=Lax`; set `VERBARIUM_SESSION_COOKIE_SECURE=true` behind HTTPS.

Sessions live in the database so that logout, a password change, a reset by
an admin, and deactivating an account all take effect immediately rather than
at expiry.

Routes declare what they need as a dependency:

```python
def endpoint(db: DbSession, user: CurrentUser): ...          # signed in
def endpoint(db: DbSession, user: AdminUser): ...            # Admin
router = APIRouter(dependencies=[Depends(require_role(Role.EDITOR))])
```

Roles are cumulative — an Approver can do everything an Editor can, per
`Role.rank`. If a role ever needs a permission a higher one lacks, that
ordering has to be replaced with an explicit permission matrix.

## The status workflow

`app/services/workflow.py` holds the transition table — which statuses an
action applies to, the role it needs, and whether a reason is mandatory. Routes
raise its exceptions and map them to status codes; the distinction between
"wrong status" (409), "wrong role" (403), and "comment missing" (422) is worth
keeping.

Each language runs its own cycle, so approving German says nothing about
English (D1). The concept shows the lowest status across its entries, with
missing languages counted as gaps rather than statuses (D17). A substantive
edit to an approved entry returns it to Draft (D19).

Status never moves through a plain update — only through
`POST /api/terms/{id}/transition` — so the rules cannot be bypassed.

Updates and transitions carry the version they were based on and are refused with 409 if the
entity has moved on (D4). SQLAlchemy's `version_id_col` alone does not cover
this: each request loads the row fresh, so it always sees the current version.

An import is the one way in that sets a status directly. It checks the role
and the required definition itself, in `app/services/csv_import.py` (D11).

## Search, terminology check, CSV

| Piece | Where |
|---|---|
| Normalising, word stems, spelling variants | `app/core/text.py` |
| Terminology check | `app/services/check.py` |
| CSV vocabulary: columns, aliases, escaping | `app/services/csv_format.py` |
| Export, import | `app/services/csv_export.py`, `csv_import.py` |

Export and term list share their filters (`concept_filters` in
`app/api/routes/concepts.py`), so both always select the same concepts.

## Frontend

```
frontend/
├── src/
│   ├── App.tsx          Router and the gate: setup → login → app
│   ├── api/
│   │   ├── client.ts    Fetch wrapper, ApiError, endpoint functions
│   │   └── types.ts     Mirrors the backend schemas
│   ├── auth/
│   │   └── SessionContext.tsx  Signed-in user, role checks
│   ├── i18n/
│   │   ├── strings.ts   German and English
│   │   └── index.tsx    Provider, language detection
│   ├── components/      Layout, badges, loading and error states; DesignationList,
│   │                    Assignment (claim/release), DuplicateHint, LanguageSelect,
│   │                    ConceptControls (domain editor, retire dialog),
│   │                    UnsavedGuard, SessionExpired
│   ├── unsaved.ts       Which forms hold unsaved text
│   ├── workspace/       useWorkspace (configured languages, loaded once),
│   │                    language helpers, localised admin conflicts
│   └── pages/           Setup, Login, TermList, NewConcept, ConceptDetail,
│                        EntryEditor, ReviewQueue, CheckText, ImportCsv,
│                        Admin, Account;
│                        designations.ts holds the designation validation
│                        shared by both editors
├── index.html
├── vite.config.ts       Dev server, /api and /health proxy to the backend
└── package.json
```

Three dependencies beyond React: `react-router`, `vite`, `typescript`. No UI
framework — the surface is small, and a dependency that dictates markup is
hard to walk back. Styling is hand-written CSS with custom properties and a
dark variant.

Routing imports come from `react-router`, not `react-router-dom`: the latter
stops at 7.x, and everything moved into `react-router` for v8.

**State.** Plain `useState` and `useEffect` against the API client; no data
layer. Filters live in the URL, so a filtered view can be sent to a colleague
and survives a reload.

**Language.** Interface strings are a plain object keyed by locale, not a
library: two languages with a few hundred keys need no plural rules or
loader. `Translations` is derived from the German set with the literal types
widened, so a missing English key is a compile error while the wording stays
free. The language follows the browser until the user chooses in the header.

Interface language and content language are separate axes — someone reading
the interface in German still maintains English terms. → D14

**Roles in the UI.** `availableActions` decides which workflow buttons an
entry offers. The backend is the authority and refuses anything else; the
frontend mirrors the rules so it does not offer a button that always fails.

**Known gap:** the backend answers in English, so an API refusal shows English
text in a German interface. The cases the UI can anticipate — a wrong password
or a throttled sign-in (401/429), a missing reason on a rejection, an invalid
designation list — are phrased locally; the rest falls through, because
the backend's wording is specific enough to be worth showing. A proper fix
means error codes the frontend can translate.

**`npm audit --audit-level=high` is a hard gate.** It can turn the build red
without anything changing here, when a new advisory lands against a
transitive dependency. That is the cost of the gate and it is worth paying:
it is what caught the router advisory that shipped with the first version of
this interface.

### Frontend tests

`npm test` runs Vitest over the logic that is worth pinning down on its own:
the API error extraction (FastAPI returns a *list* for validation errors, which
would otherwise render as `[object Object]`), the role comparison, translation
key parity between the two languages, and which workflow actions an entry
offers, and the designation rules (exactly one preferred, no blanks, no
duplicates) that both entry editors check before saving.

Components are deliberately thin so that this covers the parts that break.
The whole flow — setup, login, creating a concept, the workflow, filters — is
exercised by driving a real browser against a running stack.

## Configuration

All configuration comes from environment variables, documented in
`.env.example`. Backend variables use the `VERBARIUM_` prefix and are read by
`app/core/config.py`; the frontend reads `VITE_`-prefixed variables.

The database is selected with `VERBARIUM_DB_BACKEND` (`sqlite` or
`postgres`). `VERBARIUM_DATABASE_URL` overrides it entirely when a full
SQLAlchemy URL is needed. Application code only ever touches
`get_settings().sqlalchemy_url`, so no module needs to know which backend is
in use.

## Docker Compose

`docker compose up` starts `backend` and `frontend` against SQLite. PostgreSQL
lives behind the `postgres` profile, so it is only started when asked for:

```bash
docker compose up                       # SQLite
docker compose --profile postgres up    # PostgreSQL
```

Both services bind-mount their source directory and run in development mode
with hot reload.

`docker-compose.prod.yml` is the production stack and shares nothing with the
development one but the images:

| Service | Role |
|---|---|
| `migrate` | `alembic upgrade head`, once. The backend waits for it to succeed |
| `backend` | Same image, no reload, no source mount, not published to the host |
| `web` | Caddy (`frontend/Dockerfile`, target `web`) serving the built app and proxying `/api`, `/health`, `/docs`. Obtains HTTPS certificates for `VERBARIUM_SITE_ADDRESS` |
| `db` | PostgreSQL 18, behind the `postgres` profile |

`frontend/Dockerfile` builds both images: the `web` stage for production and,
as the last stage and so the default, the dev server.

In `production`, `Settings` refuses to start with an insecure session cookie
or an empty or development database password (`app/core/config.py`), so a
misconfigured server fails at start-up rather than running.

## CI

`.github/workflows/ci.yml` runs on every push and pull request:

| Job | What it checks |
|---|---|
| `backend` | ruff, migrations up/down/up, and pytest, once against SQLite and once against PostgreSQL (Python 3.13), plus SQLite on Python 3.14. Installs with `uv sync --locked`, so a stale `uv.lock` fails the job |
| `runtime-dependencies` | The app imports after `uv sync --no-dev` — the image's install — without the dev extras |
| `frontend` | `npm ci`, ESLint, tests, type check, production build, `npm audit` |
| `stack` | `docker compose up` in both database configurations, asserting the health payload, that the schema exists, the frontend shell, and the dev server proxy |
| `production-stack` | `docker-compose.prod.yml` with `.env.prod.example`, in both database configurations: migrations ran as their own step, production mode, Caddy serving the app and client-side routes, and an insecure configuration refused |

The `stack` job is the one that matters for "does it actually run": it builds
the images, starts the compose stack, and fails if the instance is not usable.

Two of these jobs exist because of failures that everything else missed:

- `runtime-dependencies` — the backend job and every developer install the dev
  extras, so a dependency declared in the wrong group only surfaces when the
  image fails to start.
- The stack job's setup check — `/health` only asks whether the connection
  works. It answers 503 without one, but `ok` against a database with no tables at all, so the
  health check alone cannot tell a working instance from an empty one.

The development stack runs `alembic upgrade head` before starting the server,
so `docker compose up` on a fresh volume gives a usable instance. The
production stack runs migrations as their own step instead, where a failure
stops the rollout rather than restarting a container.

`.github/workflows/docs.yml` builds the documentation site with `--strict` on
every push and pull request, and publishes it to GitHub Pages from `main`.
