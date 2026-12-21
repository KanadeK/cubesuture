# CubeSuture

[简体中文](README.zh-CN.md)

Recover a defensible cubemap from six scrambled face images.

CubeSuture is an offline command-line tool that searches face placement and in-plane
rotation, measures all 12 cube seams, explains whether the best answer is unique, and can
write corrected PNG copies without touching the originals. It is for asset pipelines where
six skybox faces exist but their names, order, or rotations cannot be trusted.

> Pixel continuity can recover a self-consistent cube. It cannot recover absolute world
> direction without an anchor supplied by you.

## What it does

- Searches all six face positions and four rotations; horizontal mirroring is opt-in.
- Reports the best and runner-up scores, confidence gap, and every oriented seam score.
- Distinguishes a passing solution from valid-but-ambiguous or discontinuous input.
- Emits deterministic JSON and a self-contained, script-free HTML contact sheet.
- Optionally writes canonical `front/right/back/left/up/down` PNG copies.
- Runs locally, performs no network requests, and refuses to overwrite any output path.

CubeSuture does not convert panoramas, blend pixels, generate mipmaps, or promise a rendering
engine's absolute orientation. See [scope and design](docs/spec.md) for the exact v0.1 contract.

## Quick start

Python 3.11 or newer is required. From a source checkout with
[uv](https://docs.astral.sh/uv/):

```console
uv sync --dev
uv run cubesuture validate examples/scrambled/manifest.json
uv run cubesuture solve examples/scrambled/manifest.json \
  --output build/example-report \
  --emit-faces \
  --max-seam-score 0.001 \
  --min-confidence-gap 0.001
```

On PowerShell, put the command on one line or replace each `\` with a backtick. The output
directory must not already exist. A successful run prints:

```text
pass: wrote report to build/example-report
```

Open `build/example-report/report.html` to inspect the assignments and seam table. Machine
consumers should read `report.json`; corrected copies are under `faces/` when
`--emit-faces` is present.

To install a release wheel instead of cloning the repository:

```console
python -m pip install cubesuture-0.1.0-py3-none-any.whl
cubesuture --version
```

## Manifest

```json
{
  "schema_version": 1,
  "mode": "infer",
  "faces": [
    {"id": "north-window", "file": "a.png"},
    {"id": "east-stripe", "file": "b.png"},
    {"id": "rear-grid", "file": "c.png"},
    {"id": "west-mark", "file": "d.png"},
    {"id": "zenith", "file": "e.png"},
    {"id": "nadir", "file": "f.png"}
  ],
  "anchor": {"face_id": "north-window", "slot": "front"}
}
```

Paths are relative to the manifest. Files must be six unique, equal-size square PNG, JPEG,
or WebP images. `anchor` is optional; without it, the result is only a relative arrangement
and the report says so. For auditing an arrangement you already know, use `mode: "locked"`
and declare every face's `slot`, `rotation`, and optional `mirror`.

The complete schema and transform semantics are in [the specification](docs/spec.md).

## Outcomes and exit codes

| Exit | Meaning | Next action |
| --- | --- | --- |
| `0` | Validation passed, or one solution meets both policies | Inspect or consume the report |
| `1` | Input is valid, but the result is ambiguous or a seam is too poor | Read `findings` and the highest seam scores |
| `2` | CLI, manifest, image, or output boundary is invalid | Fix the printed error; no solution is claimed |

Exit `1` still writes evidence. Exit `2` creates no report when input validation fails.
[Troubleshooting](docs/troubleshooting.md) gives exact repair and retry paths.

## Reproduce all checks

```console
uv run python scripts/check.py
```

That single gate runs formatting/lint checks, strict type checking, branch coverage, dependency
audit, source and wheel builds, an isolated wheel install, and installed-CLI example solves.
The same gate runs in CI on Linux and Windows. See [acceptance](docs/acceptance.md) for the
observable pass criteria.

## Why another cubemap tool?

Popular cubemap projects already do conversion, filtering, mip generation, previews, and seam
blending well. CubeSuture stays on a narrower missing path: recover and audit six unknown face
files before they enter those tools. The dated comparison and its limitations are recorded in
[research](docs/research.md).

## Project map

- [Architecture](docs/architecture.md) — data flow, geometry, solver, and trust boundaries.
- [Specification](docs/spec.md) — public CLI, manifest, JSON, limits, and non-goals.
- [Acceptance](docs/acceptance.md) — one-command and manual release checks.
- [Troubleshooting](docs/troubleshooting.md) — failure diagnosis and safe retry steps.
- [Contributing](CONTRIBUTING.md) and [security policy](SECURITY.md).

## License

[MITNC-1.0](LICENSE) © 2026 KanadeK.
