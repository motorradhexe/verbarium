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

Check a text for forbidden and deprecated designations:

```bash
curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"language": "de", "text": "Der Malgrad ist zu fein."}' \
  https://terms.example.org/api/check
```

Approved entries as CSV, with the same filters as `/api/concepts`:

```bash
curl -b cookies.txt -o terms.csv \
  'https://terms.example.org/api/export/csv?layout=designations'
```

Import CSV (*editor* role). Without `"dry_run": false` it only reports what
would happen:

```bash
jq -Rs '{content: ., default_language: "de", dry_run: true}' terms.csv |
  curl -b cookies.txt -H 'Content-Type: application/json' -d @- \
  https://terms.example.org/api/import/csv
```

## Things to know

- **Paging.** `GET /api/concepts` returns up to 50 concepts per call
  by default (`limit`, up to 200) together with the `total`; page with `offset`.
- **Concurrent edits.** Updates and workflow steps carry the `version` the client last read. If
  the record changed in between, the API answers `409 Conflict` instead of
  overwriting.
- **Unapproved content.** Lists include entries in every status. Filter by
  `status=approved` when only binding terms are wanted.
- **Findings.** `start` and `end` of the text check count Unicode characters.
  JavaScript, Java, and C# count emoji twice and have to convert.
- **Errors** are JSON with a `detail` field, in English.
- **Health.** `GET /health` (no `/api` prefix, no sign-in) for monitoring.
  It answers `503` when the database cannot be reached.
