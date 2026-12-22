# Verbarium

[![CI](https://github.com/motorradhexe/verbarium/actions/workflows/ci.yml/badge.svg)](https://github.com/motorradhexe/verbarium/actions/workflows/ci.yml)

> Terminology Management for People Who Care About Words

Open-source, self-hosted terminology management for technical writers,
translators, and cross-functional teams. AI-ready, not FULL-AI: every feature
works without an AI provider, and AI enriches where you configure it with your
own API key.

**Status: early development.** Usable end to end: set up an instance, sign in,
create concepts with an entry per language, move them through the review
workflow, and find them again through search, filters, and the gap view.
Every designation carries its own usage status, usage note, and grammar.
Reviewers work from a review queue and claim entries; contributors follow
their own proposals; a duplicate hint warns while typing. The
interface is available in German and English. Glossaries come in and go out
as CSV, and a terminology check finds forbidden designations in a text. TBX
and AI enrichment are next. See
[`REQUIREMENTS.md`](REQUIREMENTS.md)
for the full scope and roadmap, [`STRUCTURE.md`](STRUCTURE.md) for the
repository layout, and [`docs/DATA-MODEL-DECISIONS.md`](docs/DATA-MODEL-DECISIONS.md)
for why the model looks the way it does.

## Documentation

**[motorradhexe.github.io/verbarium](https://motorradhexe.github.io/verbarium/)**
— user guide, administration, and API, in English and
[German](https://motorradhexe.github.io/verbarium/de/). The sources are in
[`docs/`](docs/); how to build them is in [`CONTRIBUTING.md`](CONTRIBUTING.md#documentation).

## Running in production

```bash
cp .env.prod.example .env.prod     # set your domain and a database password
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

Caddy serves the app and obtains an HTTPS certificate for your domain;
migrations run as their own step before the backend starts. Backups, updates,
and accounts are covered in the
[administration guide](https://motorradhexe.github.io/verbarium/admin/install/).

## Quick start (development)

```bash
cp .env.example .env       # optional — defaults work out of the box
docker compose up
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| Health check | http://localhost:8000/health |
| API docs | http://localhost:8000/docs |

Both services run with hot reload and bind-mount their source directory, so
edits are picked up without a rebuild. This stack is for development only —
see *Running in production* above for a server.

### First run

Open http://localhost:5173. A fresh instance has no accounts, so the setup
wizard appears: name the workspace, choose the content languages, and create
the first Admin. It closes itself once an account exists.

Further accounts are created by an Admin on the Administration page — there is
no self-registration.

### With PostgreSQL

SQLite is the default. For team deployments, start the PostgreSQL profile and
switch the backend over:

```bash
# in .env
VERBARIUM_DB_BACKEND=postgres

docker compose --profile postgres up
```

## Running without Docker

**Backend** (Python 3.13+, [uv](https://docs.astral.sh/uv/)):

```bash
cd backend
uv sync --extra dev
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
uv run pytest
```

Dependencies are pinned in `backend/uv.lock`. After changing them in
`pyproject.toml`, run `uv lock` and commit both files; CI refuses a lockfile
that no longer matches.

**Frontend** (Node 22.22+ or 24+):

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` and `/health` to `http://localhost:8000`;
override with `VITE_API_PROXY_TARGET`.

## Configuration

All settings come from environment variables and are documented in
[`.env.example`](.env.example). Backend variables use the `VERBARIUM_` prefix.

## Troubleshooting

**Frontend dependencies changed.** `node_modules` lives in an anonymous volume
so the bind-mounted host directory cannot shadow it. After changing
`package.json`, refresh it explicitly:

```bash
docker compose up --build --renew-anon-volumes frontend
```

**Start from a clean database.** `docker compose down -v` removes the SQLite
and PostgreSQL volumes along with the containers.

**Volumes from before PostgreSQL 18.** The stack moved from PostgreSQL 16 to
18, and the backend now runs as an unprivileged user. A volume created by the
earlier setup fails on both counts — PostgreSQL refuses a data directory from
another major version, and the backend cannot write to a root-owned SQLite
volume. In development, recreate them with `docker compose down -v`.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python / FastAPI |
| Frontend | React / Vite / TypeScript |
| Database | SQLite (default) or PostgreSQL |
| Deployment | Docker Compose |

## License

MIT — see [`LICENSE`](LICENSE).
