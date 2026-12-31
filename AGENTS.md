# Repository Guidelines

France Compute Watch is an evidence-first local database for major French data center and
compute infrastructure projects. The Python package in `src/france_compute_watch` contains
SQLAlchemy persistence, Pydantic validation, deterministic claim resolution, CSV import,
reporting, and a Typer CLI.

Use these commands before considering work complete:

```bash
uv sync
uv run pytest
uv run ruff check .
uv run fcw init
```

- Preserve provenance for every factual claim. Never invent real-world data.
- Never overwrite or delete older claims when a source disagrees.
- Keep tests offline and use explicitly fictional fixtures.
- Document every schema or resolution-rule change in `docs/DATA_MODEL.md`.
- Keep code, filenames, comments, CLI text, configuration, and documentation in English.
- Keep the static dashboard (`dashboard/index.html`) generated solely from canonical exports; do not introduce backend servers, cloud deployment, or automatic satellite/scraping writes to canonical tables unless requested.

