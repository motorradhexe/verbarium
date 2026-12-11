# Troubleshooting

Start with the logs:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod logs --tail 100
```

**"Refusing to start in production …"** — the backend or `migrate` names the
setting: the session cookie must be secure, and the database password must be
set and not `verbarium`. Fix `.env.prod` and start again.

**The backend does not start, `migrate` failed.** Look at
`logs migrate`. A migration error leaves the backend stopped on purpose.
Restore the last backup if the cause is not clear.

**No HTTPS certificate.** Caddy needs ports 80 and 443 reachable from the
internet and a DNS record for `VERBARIUM_SITE_ADDRESS` pointing to the server.
`logs web` shows what the certificate authority answered.

**Signing in works, but the next page asks to sign in again.** The browser
dropped the secure cookie because the page was served over plain HTTP. Use
HTTPS, or `http://localhost` for a trial.

**"Too many failed sign-ins".** The throttling (see [Security](security.md))
lifts after 15 minutes. Restarting the backend lifts it at once.

**Someone forgot their password.** See [Setting a new password](accounts.md#setting-a-new-password).

**"Someone else changed this entry".** Two people edited the same entry; the
later save was refused so that nothing is overwritten. Reload and edit again.

**The database volume is from an older PostgreSQL.** PostgreSQL refuses a data
directory from another major version. Restore a dump into a fresh volume.
