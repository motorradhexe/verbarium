# Backup and restore

Back up the database. Everything Verbarium knows — concepts, entries,
history, comments, accounts — is in it. The containers themselves hold no
data and can be rebuilt at any time.

The commands below use this shorthand:

```bash
alias vb='docker compose -f docker-compose.prod.yml --env-file .env.prod'
```

## PostgreSQL

Backup, while the stack is running:

```bash
vb exec -T db pg_dump -U verbarium -Fc verbarium > verbarium-$(date +%F).dump
```

Restore:

```bash
vb stop backend
vb exec -T db pg_restore -U verbarium -d verbarium --clean --if-exists < verbarium-2026-12-11.dump
vb start backend
```

## SQLite

Copying the file while the backend writes to it can produce a broken copy.
Use SQLite's own backup instead:

```bash
vb exec backend python -c "import sqlite3; sqlite3.connect('/app/data/verbarium.db').backup(sqlite3.connect('/app/data/backup.db'))"
vb cp backend:/app/data/backup.db verbarium-$(date +%F).db
```

Restore:

```bash
vb stop backend
vb cp verbarium-2026-12-11.db backend:/app/data/verbarium.db
vb run --rm --no-deps --user root backend sh -c "rm -f /app/data/verbarium.db-wal /app/data/verbarium.db-shm && chown verbarium:verbarium /app/data/verbarium.db"
vb start backend
```

`docker cp` creates the file as `root`. The backend runs as the user
`verbarium` and, without the `chown` step, could only read it: sign-ins and
edits would fail. The same step removes `verbarium.db-wal` and
`verbarium.db-shm`, SQLite's working files. They belong to the database you
are replacing; left in place, they could damage the restored one.

## Recommendations

- Back up daily, for example with a cron job, and keep several generations.
- Store backups on another machine.
- Back up before every update.
- Test a restore now and then — on a second instance, not the live one.
- Also keep `.env.prod`. It is small, but it holds the database password.

The `caddy_data` volume holds the HTTPS certificates. Losing it is harmless:
Caddy requests new ones.
