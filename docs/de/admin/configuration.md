# Konfiguration

Alle Einstellungen sind Umgebungsvariablen. Im Betrieb kommen sie aus
`.env.prod` (Vorlage: `.env.prod.example`), in der Entwicklung aus `.env`
(Vorlage: `.env.example`). Einstellungen des Backends beginnen mit
`VERBARIUM_`.

Nach einer Änderung an `.env.prod` übernimmst du sie mit:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
```

## Adresse und Ports (Betrieb)

| Variable | Standard | Bedeutung |
|---|---|---|
| `VERBARIUM_SITE_ADDRESS` | `:80` | Domain für automatisches HTTPS oder `:80` für reines HTTP |
| `VERBARIUM_HTTP_PORT` | `80` | Port auf dem Server für HTTP |
| `VERBARIUM_HTTPS_PORT` | `443` | Port auf dem Server für HTTPS |

## Anwendung

| Variable | Standard | Bedeutung |
|---|---|---|
| `VERBARIUM_ENVIRONMENT` | `development` | `production` im Produktions-Stack. Im Betrieb startet das Backend nicht mit unsicheren Einstellungen (siehe [Sicherheit](security.md)). |
| `VERBARIUM_LOG_LEVEL` | `info` | `critical`, `error`, `warning`, `info`, `debug` |
| `VERBARIUM_CORS_ORIGINS` | `http://localhost:5173` (Entwicklung), leer (Betrieb) | Origins, die die API aus dem Browser aufrufen dürfen. Unnötig, wenn Browser und API dieselbe Adresse nutzen wie im Produktions-Stack. |
| `VERBARIUM_API_PREFIX` | `/api` | Pfadpräfix der API |

## Anmeldung und Sitzungen

| Variable | Standard | Bedeutung |
|---|---|---|
| `VERBARIUM_SESSION_COOKIE_SECURE` | `false` (Entwicklung), `true` (Betrieb) | Sitzungscookie nur über HTTPS senden. Im Betrieb Pflicht. |
| `VERBARIUM_SESSION_LIFETIME_HOURS` | `336` | Wie lange eine Sitzung gilt – 14 Tage |
| `VERBARIUM_SESSION_COOKIE_NAME` | `verbarium_session` | Name des Cookies |
| `VERBARIUM_MIN_PASSWORD_LENGTH` | `12` | Mindestlänge neuer Passwörter. Keine Zeichenklassen-Regeln. |
| `VERBARIUM_LOGIN_MAX_FAILURES` | `5` | Fehlgeschlagene Anmeldungen je E-Mail-Adresse, bis weitere Versuche abgewiesen werden |
| `VERBARIUM_LOGIN_FAILURE_WINDOW_MINUTES` | `15` | Zeitraum, in dem Fehlversuche zählen – und damit die längste Sperre |

## Datenbank

| Variable | Standard | Bedeutung |
|---|---|---|
| `COMPOSE_PROFILES` | `postgres` in `.env.prod.example` | Startet den PostgreSQL-Container. Für SQLite oder eine externe Datenbank entfernen. |
| `VERBARIUM_DB_BACKEND` | `postgres` (Betrieb), `sqlite` (Entwicklung) | `sqlite` oder `postgres` |
| `VERBARIUM_DATABASE_URL` | – | Vollständige SQLAlchemy-URL. Hat Vorrang vor allen anderen Datenbankeinstellungen. |
| `VERBARIUM_SQLITE_PATH` | `/app/data/verbarium.db` in Containern | SQLite-Datei |
| `VERBARIUM_POSTGRES_HOST` | `db` | PostgreSQL-Host |
| `VERBARIUM_POSTGRES_PORT` | `5432` | PostgreSQL-Port |
| `VERBARIUM_POSTGRES_USER` | `verbarium` | PostgreSQL-Benutzer |
| `VERBARIUM_POSTGRES_PASSWORD` | – (Betrieb) | Im Betrieb Pflicht; der Entwicklungsstandard `verbarium` wird abgewiesen |
| `VERBARIUM_POSTGRES_DB` | `verbarium` | Name der Datenbank |
