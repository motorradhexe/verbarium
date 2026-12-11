# Configuration

All settings are environment variables. In production they come from
`.env.prod` (template: `.env.prod.example`); in development from `.env`
(template: `.env.example`). Backend settings start with `VERBARIUM_`.

After changing `.env.prod`, apply it with:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
```

## Address and ports (production)

| Variable | Default | Meaning |
|---|---|---|
| `VERBARIUM_SITE_ADDRESS` | `:80` | Domain for automatic HTTPS, or `:80` for plain HTTP |
| `VERBARIUM_HTTP_PORT` | `80` | Host port for HTTP |
| `VERBARIUM_HTTPS_PORT` | `443` | Host port for HTTPS |

## Application

| Variable | Default | Meaning |
|---|---|---|
| `VERBARIUM_ENVIRONMENT` | `development` | `production` in the production stack. Production refuses to start with insecure settings (see [Security](security.md)). |
| `VERBARIUM_LOG_LEVEL` | `info` | `critical`, `error`, `warning`, `info`, `debug` |
| `VERBARIUM_CORS_ORIGINS` | `http://localhost:5173` (development), empty (production) | Origins allowed to call the API from a browser. Not needed when browser and API share one address, as in the production stack. |
| `VERBARIUM_API_PREFIX` | `/api` | Path prefix of the API |

## Sign-in and sessions

| Variable | Default | Meaning |
|---|---|---|
| `VERBARIUM_SESSION_COOKIE_SECURE` | `false` (development), `true` (production) | Send the session cookie over HTTPS only. Required in production. |
| `VERBARIUM_SESSION_LIFETIME_HOURS` | `336` | How long a session lasts — 14 days |
| `VERBARIUM_SESSION_COOKIE_NAME` | `verbarium_session` | Cookie name |
| `VERBARIUM_MIN_PASSWORD_LENGTH` | `12` | Minimum length of new passwords. No composition rules. |
| `VERBARIUM_LOGIN_MAX_FAILURES` | `5` | Failed sign-ins per email address before further attempts are refused |
| `VERBARIUM_LOGIN_FAILURE_WINDOW_MINUTES` | `15` | Period over which failures count, and so the longest lockout |

## Database

| Variable | Default | Meaning |
|---|---|---|
| `COMPOSE_PROFILES` | `postgres` in `.env.prod.example` | Starts the PostgreSQL container. Remove for SQLite or an external database. |
| `VERBARIUM_DB_BACKEND` | `postgres` (production), `sqlite` (development) | `sqlite` or `postgres` |
| `VERBARIUM_DATABASE_URL` | — | Full SQLAlchemy URL. Overrides every other database setting. |
| `VERBARIUM_SQLITE_PATH` | `/app/data/verbarium.db` in containers | SQLite file |
| `VERBARIUM_POSTGRES_HOST` | `db` | PostgreSQL host |
| `VERBARIUM_POSTGRES_PORT` | `5432` | PostgreSQL port |
| `VERBARIUM_POSTGRES_USER` | `verbarium` | PostgreSQL user |
| `VERBARIUM_POSTGRES_PASSWORD` | — (production) | Required in production; the development default `verbarium` is refused |
| `VERBARIUM_POSTGRES_DB` | `verbarium` | Database name |
