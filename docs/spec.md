# Spec: CubeSuture v0.1.0

## Assumptions

1. The first release is an offline Python CLI and library, not an editor plug-in or hosted UI.
2. Users provide six square PNG, JPEG, or WebP faces; repaired faces are lossless PNG.
3. Pixel continuity can infer a self-consistent cube, but not absolute world direction without an anchor.
4. v0.1 measures 8-bit sRGB edges. HDR, DDS/KTX, filtering, and seam blending are non-goals.
5. Release means public `KanadeK/cubesuture`, annotated `v0.1.0`, and verified GitHub Release assets; PyPI is not required.

## Objective

CubeSuture takes six real cubemap faces and a versioned JSON manifest. It validates the files, searches face placement and in-plane transforms, measures every canonical seam, and produces deterministic JSON plus a script-free HTML contact sheet. On request it writes transformed copies under canonical names without modifying originals.

Primary users are game, graphics, panorama, Blender, Unity, Unreal, and AI-image workflows with uncertain face ordering or rotation. Success means one reproducible command recovers the committed scrambled fixture, rejects invalid inputs, exposes ambiguous evidence, and runs from the built wheel.

## Public commands

```text
cubesuture solve MANIFEST --output DIR [--emit-faces]
                                [--allow-mirror]
                                [--max-seam-score FLOAT]
                                [--min-confidence-gap FLOAT]
cubesuture validate MANIFEST
cubesuture --version
```

Stable exit codes:

- `0`: a unique solution meets the selected seam policy, or validation succeeds;
- `1`: valid input, but the best solution is ambiguous or exceeds the seam policy;
- `2`: invalid CLI arguments, manifest, image, or output boundary.

`solve` creates no output until all inputs validate and a solution exists. It refuses an existing output path. `--emit-faces` writes `faces/front.png`, `right.png`, `back.png`, `left.png`, `up.png`, and `down.png` in the new directory.

## Manifest contract

```json
{
  "schema_version": 1,
  "mode": "infer",
  "faces": [
    {"id": "north-window", "file": "faces/a.png"},
    {"id": "blue-wall", "file": "faces/b.png"}
  ],
  "anchor": {"face_id": "north-window", "slot": "front"}
}
```

- `faces` contains exactly six unique IDs and six unique files.
- The manifest file is UTF-8 JSON and no larger than 1 MiB.
- In `infer` mode, slot and transform fields are omitted. An optional anchor fixes one face to one semantic slot with identity transform. Without one, the lexicographically first face is anchored to `front`, and the report marks absolute orientation arbitrary.
- In `locked` mode, every face declares one unique `slot`; optional `rotation` (`0`, `90`, `180`, `270`, clockwise) and `mirror` (horizontal before rotation) describe the current layout.
- Relative files resolve from the manifest directory. Inputs must be regular, readable, same-size square PNG/JPEG/WebP images, at least 4x4 and at most 64 megapixels each.
- Unknown fields fail validation so misspelled policy cannot disappear silently.

## Report contract

`report.json` uses schema `cubesuture.report.v1` and contains:

- tool version, mode, status, thresholds, and absolute-orientation caveat;
- deterministic source-to-slot assignments and transforms;
- total, mean, and maximum normalized seam scores;
- all 12 seam records with slots, edges, reversal, score, and sample count;
- runner-up score and confidence gap when a distinct runner-up exists;
- declared-layout score in locked mode;
- stable finding codes and repair text.

JSON is UTF-8, sorted, indented, newline-terminated, and has no timestamps or absolute paths. `report.html` carries the same result, embeds downscaled transformed previews, has no JavaScript or remote resources, and escapes every external string.

## Architecture

```text
src/cubesuture/
  model.py       validated types and stable report shapes
  manifest.py    JSON and image-boundary validation
  geometry.py    canonical face bases and 12 oriented seams
  imageops.py    raster loading, transforms, edge signatures, previews
  solver.py      deterministic search and confidence comparison
  report.py      JSON/HTML rendering and repaired PNG emission
  cli.py         parsing and exit-code mapping
tests/            unit, integration, CLI, and package-facing tests
examples/         fictional continuous cube and broken inputs
docs/             research, architecture, repair, acceptance
scripts/check.py  one release gate used locally and in CI
tasks/            implementation plan and completion ledger
```

Dependency direction is `cli -> manifest/solver/report -> model/geometry/imageops`. Internal modules trust validated domain objects.

## Code style

```python
@dataclass(frozen=True, slots=True)
class Transform:
    rotation: Literal[0, 90, 180, 270]
    mirror: bool = False


def normalized_edge_error(left: EdgeSamples, right: EdgeSamples) -> float:
    return sum(abs(a - b) for a, b in zip(left.values, right.values, strict=True)) / (
        len(left.values) * 255
    )
```

- Lowercase modules, `snake_case` functions, immutable domain values, explicit return types.
- Prefer direct functions over service classes or speculative abstractions.
- Sort public results by canonical order, never filesystem or hash iteration order.

## Testing strategy

- Unit tests prove geometry, transforms, edge scoring, and stable tie-breaking.
- Solver tests generate a continuous cube, scramble order/rotation, and prove recovery and ambiguity.
- Boundary tests cover malformed JSON, unknown keys, duplicates, non-square/mismatched/oversized images, and existing outputs.
- Integration tests invoke the console entry point, verify exits `0/1/2`, inspect escaped no-script HTML, and reopen repaired PNGs.
- The full gate requires at least 90% branch coverage, Ruff, strict mypy, dependency audit, deterministic examples, wheel/sdist build, isolated wheel install, and installed CLI execution.

## Boundaries

- Always: preserve originals; validate at file/CLI boundaries; bound pixels and search; escape HTML; fail loudly; run tests before commits.
- Ask first: runtime dependencies, formats, engine presets, network access, or overwrite behavior.
- Never: upload images, execute input, follow remote URLs, overwrite paths, invent absolute orientation, alter seam pixels, or call scores a rendering guarantee.

## Success criteria

1. The scrambled fictional fixture recovers the expected relative layout and emitted faces reopen.
2. A discontinuous cube exits `1` with per-seam evidence; an invalid manifest exits `2` and creates nothing.
3. Repeated solves produce byte-identical JSON and stable assignment ordering.
4. `uv run python scripts/check.py` passes code, test, package, install, example, and audit gates.
5. GitHub CI passes on Linux and Windows; repo, exact tag, non-draft Release, assets, contributors, and a fresh installed command are verified before Gmail.

## Deferred from v0.1

HDR/EXR, DDS/KTX, mip levels, GPU filtering, seam blending, panorama conversion, interactive previews, and editor plug-ins. Any future engine preset needs engine-specific fixtures and documentation; v0.1 exposes only a neutral right-handed `front/right/back/left/up/down` convention.
