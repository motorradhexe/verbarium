# REST API

Everything the interface does goes through a JSON API under `/api`. Its
complete, interactive reference is part of every instance:

- `https://<your instance>/docs` — try every operation in the browser
- `https://<your instance>/openapi.json` — the OpenAPI description, for
  generating clients

## Signing in

The API uses the same session cookie as the interface. Sign in with
`POST /api/auth/login` and send the cookie with every further request:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "bot@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login
```

Create a dedicated account for each integration, with the lowest role it
needs — usually *viewer*.

## Examples

Search, approved entries only:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?query=grind&status=approved'
```

Concepts without an English entry:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?missing_language=en'
```

Changed since a date:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?date_field=changed&date_from=2026-12-01'
```

Similar designations — the duplicate hint:

```bash
curl -b cookies.txt 'https://terms.example.org/api/terms/similar?text=Mahlgrad&language=de'
```

The review queue of the signed-in reviewer:

```bash
curl -b cookies.txt 'https://terms.example.org/api/terms/review-queue?scope=open'
```

## Things to know

- **Paging.** `GET /api/concepts` and `GET /api/terms/review-queue` return up
  to 50 `items` per call by default (`limit`, up to 200) together with the
  `total`; page with `offset`.
- **Order.** `GET /api/concepts` starts with the latest change. For
  alphabetical order, use `sort=term` with `sort_language=de`; `order=asc` or
  `order=desc` sets the direction.
- **Concurrent edits.** Updates and workflow steps carry the `version` the client last read. If
  the record changed in between, the API answers `409 Conflict` instead of
  overwriting.
- **Unapproved content.** Lists include entries in every status. Filter by
  `status=approved` when only binding terms are wanted.
- **Errors** are JSON with a `detail` field, in English.
- **Health.** `GET /health` (no `/api` prefix, no sign-in) for monitoring.
  It answers `503` when the database cannot be reached.
