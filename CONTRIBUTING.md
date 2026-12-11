# Contributing

Thank you for helping. Verbarium is small and opinionated; reading these three
documents first saves the most back-and-forth:

- [`REQUIREMENTS.md`](REQUIREMENTS.md) — scope and roadmap
- [`docs/DATA-MODEL-DECISIONS.md`](docs/DATA-MODEL-DECISIONS.md) — why the
  model looks the way it does
- [`STRUCTURE.md`](STRUCTURE.md) — where code goes

## Before you start

For anything beyond a small fix, open an issue first. Changes that touch the
data model or the workflow usually need a decision recorded in
`DATA-MODEL-DECISIONS.md`, and that is easier to agree on before the code
exists.

## Making the change

Set up as described in the [README](README.md#running-without-docker), then
run what CI runs:

```bash
cd backend
uv run ruff check .
uv run pytest
```

```bash
cd frontend
npm run lint
npm test
npm run build
```

- **Backend dependencies** change in `pyproject.toml`; run `uv lock` and
  commit `uv.lock` with it.
- **Migrations:** one Alembic revision per schema change. CI applies, rolls
  back, and re-applies every migration on SQLite and PostgreSQL.
- **Interface text** goes into both languages in `frontend/src/i18n/strings.ts`.
- **Commit messages** say why, not only what.

## Pull requests

Target `main`. CI must be green. Keep a pull request to one concern, so it
can be reviewed and reverted on its own.

## License

Contributions are accepted under the project's [MIT License](LICENSE).
