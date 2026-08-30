# Acceptance

The release gate is the authoritative developer check:

```console
uv sync --dev --locked
uv run python scripts/check.py
```

It must exit `0` on both Windows and Linux. The gate owns fresh temporary directories and proves:

1. Ruff formatting and lint checks pass.
2. Strict mypy passes for `src/` and `scripts/`.
3. All tests pass with at least 90% branch coverage.
4. The locked runtime dependency set has no known audited vulnerabilities.
5. Both sdist and wheel build from the checkout.
6. The wheel installs into a clean virtual environment.
7. Regenerated manifests match after platform newline normalization, and regenerated PNGs match decoded mode, size, and pixels.
8. The installed `cubesuture` command validates and solves the committed scrambled example.
9. The installed command returns `1` for the ambiguous example and `2` for the invalid example.
10. The successful report contains six assignments, 12 seams, and six reopenable emitted PNGs.

## Manual observable checks

Use output directories that do not already exist.

### Valid recovery

```console
uv run cubesuture solve examples/scrambled/manifest.json --output build/manual-pass --emit-faces --max-seam-score 0.001 --min-confidence-gap 0.001
```

Expected: exit `0`, status `pass`, zero seam score for the generated fixture, six canonical PNGs,
and a script-free HTML report.

### Ambiguity evidence

```console
uv run cubesuture solve examples/ambiguous/manifest.json --output build/manual-review
```

Expected: exit `1`; `report.json` status is `review` and includes
`ambiguous-solution`. The evidence directory still exists.

### Invalid input

```console
uv run cubesuture solve examples/invalid/manifest.json --output build/manual-invalid
```

Expected: exit `2`, stderr names unknown field `mdoe`, and `build/manual-invalid` is not created.

## Remote release checks

Before announcing a release, verify all of the following against GitHub, not only the local
checkout:

- public repository default branch is `main` and CI is green;
- annotated tag is exactly `v0.1.0` and resolves to the intended release commit;
- GitHub Release is neither draft nor prerelease;
- wheel, sdist, and example archive assets download successfully;
- a fresh environment installs the downloaded wheel and completes the valid recovery command;
- the contributors list contains only expected identities.

A passing local gate is technical evidence. It does not replace visual judgment on a user's real
cubemap or engine-specific rendering acceptance.
