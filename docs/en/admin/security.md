# Security

## What Verbarium does

- **Passwords** are stored as Argon2id hashes. New passwords need at least 12
  characters; there are no composition rules, because length helps and forced
  special characters mostly produce predictable patterns.
- **Sessions** are stored on the server. The browser holds a random token in
  a cookie that scripts cannot read (`HttpOnly`), that is not sent with
  requests from other sites (`SameSite=Lax`), and — in production — that is
  only sent over HTTPS (`Secure`).
- **Sign-in throttling.** After 5 failed attempts for an email address within
  15 minutes, further attempts for that address are refused until the
  window has passed. The counter lives in the backend process, so a restart
  resets it.
- **Deactivating an account** ends its sessions immediately.
- **Production refuses insecure settings.** With `VERBARIUM_ENVIRONMENT=production`,
  the backend does not start if the session cookie is not secure or the
  database password is empty or the development default.
- **Caddy** sets `X-Content-Type-Options`, `X-Frame-Options`, and
  `Referrer-Policy`, and only the web server is reachable from outside.

## What you should do

- Run production behind HTTPS — the production stack does this for you with
  a domain.
- Keep `.env.prod` readable only for administrators.
- Install updates; Verbarium's dependencies are updated weekly.
- Give people the lowest role that lets them work. Few admins.
- Deactivate accounts of people who leave.
- [Back up](backup.md) regularly.

## Reporting a vulnerability

Please do not open a public issue. See `SECURITY.md` in the repository for how
to report a vulnerability privately.
