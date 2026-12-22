# Installing

Verbarium runs as a Docker Compose stack. You need a Linux server with Docker
Engine and the Compose plugin, and — for HTTPS — a domain name whose DNS
record points to the server.

The repository contains two stacks:

| File | Purpose |
|---|---|
| `docker-compose.prod.yml` | **Production.** Built frontend, Caddy with automatic HTTPS, PostgreSQL, migrations as their own step. |
| `docker-compose.yml` | Development. Hot reload, source mounted into the containers. Not for servers. |

## Production install

```bash
git clone https://github.com/motorradhexe/verbarium.git
cd verbarium
cp .env.prod.example .env.prod
```

Edit `.env.prod`:

- `VERBARIUM_SITE_ADDRESS` — your domain, for example `terms.example.org`.
- `VERBARIUM_POSTGRES_PASSWORD` — a long random password, for example from
  `openssl rand -base64 32`.

Then start the stack:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

Open `https://terms.example.org` and continue with [First run](first-run.md).

## What runs

| Service | Role |
|---|---|
| `web` | Caddy. Serves the interface, forwards `/api`, `/health`, and `/docs` to the backend, and obtains and renews the HTTPS certificate. The only service reachable from outside. |
| `backend` | The API. |
| `migrate` | Brings the database schema up to date, then exits. The backend only starts once it has succeeded. |
| `db` | PostgreSQL 18. |

Data lives in Docker volumes: `postgres_data` (the database), `backend_data`
(the SQLite file, if you use SQLite), and `caddy_data` (certificates).

## Without a domain

For a trial run, set `VERBARIUM_SITE_ADDRESS=:80` and open
`http://localhost`. Browsers accept the secure session cookie on `localhost`,
so signing in works. On any other address over plain HTTP it does not: use a
domain with HTTPS.

## Behind an existing reverse proxy

If another proxy already terminates TLS, set `VERBARIUM_SITE_ADDRESS=:80`,
change `VERBARIUM_HTTP_PORT` to a free port, and forward your proxy to it.
Keep `VERBARIUM_SESSION_COOKIE_SECURE=true`: the browser still talks HTTPS.

## SQLite instead of PostgreSQL

For a single user or a small team, SQLite is enough. In `.env.prod`, remove
the `COMPOSE_PROFILES=postgres` line and set `VERBARIUM_DB_BACKEND=sqlite`.
The database password is then not needed.

To use a database outside the stack, set `VERBARIUM_DATABASE_URL` and remove
`COMPOSE_PROFILES=postgres`.

## Checking the installation

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
curl https://terms.example.org/health
```

`/health` reports the version, `"environment": "production"`, the database
type, and whether the connection works. Without a database connection it
answers `503`.
