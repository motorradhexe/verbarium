# Updates

1. [Back up](backup.md) the database.
2. Fetch the new version and restart the stack:

    ```bash
    git pull
    docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
    ```

The `migrate` service brings the database schema up to date before the
backend starts. If a migration fails, the backend does not start and the old
data is untouched apart from what the failed step changed; the log says why:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod logs migrate
```

To go back to the previous version, check out the previous release and
restore the backup made in step 1. Migrations can be reversed in principle,
but a restore is the safer way back.

Read the release notes before updating: they mention changes that need
action, such as a new required setting.

## PostgreSQL major versions

The stack uses PostgreSQL 18. A future switch to a new major version needs a
dump and restore: PostgreSQL does not open a data directory from another major
version. The release notes will say when that is due.
