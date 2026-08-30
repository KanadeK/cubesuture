# Contributing

CubeSuture favors small, evidence-backed changes to its single offline pipeline.

## Set up

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```console
git clone https://github.com/KanadeK/cubesuture.git
cd cubesuture
uv sync --dev --locked
uv run python scripts/check.py
```

## Change workflow

1. Describe the user-visible behavior and success criterion.
2. Add or update a failing test before changing behavior.
3. Implement the smallest complete fix at the authoritative module boundary.
4. Run the focused test, then the full gate.
5. Update `docs/spec.md` for public CLI, manifest, report, or exit-code changes.
6. Add an ADR under `docs/decisions/` only for a costly-to-reverse decision.

Do not add network access, runtime dependencies, input formats, overwrite behavior, fallback
implementations, or engine presets without an accepted design discussion and representative
fixtures. Do not use real private panoramas in tests; generated fictional images are sufficient.

## Pull requests

Include the problem, root cause or design reason, observable behavior, and exact verification
commands. A green test suite is necessary but does not prove subjective rendering quality.

By contributing, you agree that your contribution is licensed under the repository's MIT License.
