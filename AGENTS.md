# CubeSuture contributor rules

## Stack and commands

- Python 3.11+, Pillow, uv, pytest, Ruff, and mypy.
- Focused tests: `uv run pytest tests/test_<area>.py -q`.
- Full gate: `uv run python scripts/check.py`.
- Build: `uv build`.

## Conventions

- Validate manifests, image metadata, and output paths only at the CLI/file boundary.
- Keep the solver deterministic: stable input ordering, stable tie-breaking, stable JSON.
- Use explicit dataclasses and typed functions; do not introduce a framework or plugin system.
- Tests describe observable behavior and use fictional generated cubemaps.
- Public JSON keys and exit codes are contracts documented in `docs/spec.md`.

## Boundaries

- Never overwrite source images or an existing output directory.
- Never fetch remote images, run image metadata as commands, or embed unsanitized text in HTML.
- Never claim that pixels alone determine absolute world orientation.
- Run the full gate before every release commit or tag.
