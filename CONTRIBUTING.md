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
- **Visible changes** need the user or administration guide updated in
  **both** languages, `docs/en/` and `docs/de/`, under the same file name.
  Use the wording of the interface. If the screens changed, regenerate the
  screenshots (see below).
- **Commit messages** say why, not only what.

## Documentation

The documentation site lives in `docs/`: `docs/en/` and `docs/de/` hold the
pages, `mkdocs.yml` and `mkdocs.de.yml` the navigation of each language,
`docs/mkdocs-base.yml` what both share. Each language is its own build; the
language switcher in the header connects them.

```bash
pip install -r docs/requirements.txt
sh docs/scripts/build.sh          # both languages into site/, strict
mkdocs serve                      # English, with live reload
mkdocs serve -f mkdocs.de.yml     # German
```

`build.sh` fails when a page exists in one language only, and on any broken
link, anchor, or image. `backend/tests/test_docs.py` checks the workflow table
in the user guide against the workflow rules.

**Screenshots** are generated, not taken by hand, so they can be renewed
after every interface change in both languages at once:

```bash
docker compose down -v && docker compose up -d   # an empty instance
cd frontend
npm install --no-save playwright && npx playwright install chromium
node ../docs/scripts/screenshots.mjs
```

The script runs the setup wizard, fills the instance with a small coffee
glossary, and writes `docs/{de,en}/assets/screenshots/`.

**Toolchain.** MkDocs 1.6 with Material for MkDocs, without plugins, so the
site builds with the two packages in `docs/requirements.txt` alone. Material
for MkDocs is in maintenance until its end of life on 5 May 2027; its
successor Zensical, by the same team, reads the same `mkdocs.yml`. Migrate
once Zensical supports what this site uses — two language builds,
`INHERIT`, and the snippet include of `DATA-MODEL-DECISIONS.md` — and before
May 2027. MkDocs 2 is not an option: it drops the theme and plugin API that
Material relies on.

## Pull requests

Target `main`. CI must be green. Keep a pull request to one concern, so it
can be reviewed and reverted on its own.

## License

Contributions are accepted under the project's [MIT License](LICENSE).
