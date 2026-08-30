# Architecture

CubeSuture has one authoritative pipeline from untrusted files to immutable evidence:

```text
manifest + six images
        |
        v
boundary validation -----> exit 2, no solution
        |
        v
canonical edge samples
        |
        v
deterministic layout search or locked-layout audit
        |
        v
12 seam records + findings
        |
        v
create-only JSON / HTML / optional PNG copies -----> exit 0 or 1
```

## Module ownership

| Module | Authority |
| --- | --- |
| `manifest.py` | JSON shape, path resolution, image decoding, and all external-input limits |
| `model.py` | Immutable validated values and stable result shapes |
| `geometry.py` | Right-handed canonical face bases and the pairing/direction of 12 seams |
| `imageops.py` | Mirror-before-clockwise-rotation semantics, edge sampling, normalized RGB error |
| `solver.py` | Placement/transform search, deterministic tie breaking, policy findings |
| `report.py` | Stable JSON, escaped script-free HTML, and transformed PNG copies |
| `cli.py` | Public arguments, human output, and exit-code mapping |

Internal modules receive validated domain objects and do not repeat boundary validation.

## Geometry and score

The neutral coordinate system is right-handed with `front` facing +Z, `right` +X, `up` +Y.
Every face defines a normal plus horizontal and vertical image axes. Matching 3D corner pairs
derive the 12 seam relationships and whether the second edge must be reversed; the relationship
is not maintained as a second handwritten table.

Each candidate transform is applied to an RGB copy. Its four edge signatures are cached. A seam
score is the mean absolute channel difference divided by 255, so each seam lies in `[0, 1]`.
The total is the sum of 12 seam scores and the maximum preserves the worst local defect.

## Search and determinism

In `infer` mode one identity-transform face is fixed to a semantic slot. It is either the user
anchor or the lexicographically first face fixed to `front`; the latter removes rotationally
equivalent duplicates but makes absolute orientation arbitrary.

The remaining five files are permuted across five slots. Four rotations are evaluated per face,
or eight mirror/rotation transforms when `--allow-mirror` is explicit. Pairwise edge costs are
cached. Candidates sort by total score, maximum seam score, then a stable assignment signature.
That same ordering selects the runner-up and makes repeated JSON byte-identical.

In `locked` mode no search occurs. The declared six assignments are scored against the same
geometry and policy, making audit and inference share one evidence model.

## Trust and side-effect boundaries

- Manifest size is limited to 1 MiB; each decoded face is 4x4 through 64 megapixels.
- Files must be six unique, regular, readable, same-size square PNG/JPEG/WebP images.
- Unknown JSON keys fail so a misspelled policy cannot silently disappear.
- Absolute source paths are accepted for reading but reduced to a filename in public reports.
- HTML escapes input strings, embeds only data-URI previews, loads no script or remote resource,
  and declares a restrictive content-security policy.
- The output directory is created once and must not exist. Originals are never written.
- External failures become exit `2`; unexpected internal defects are not swallowed.

## Deliberate limits

The solver compares only boundary pixels in 8-bit sRGB. Similar scenes, flat colors, unrelated
crops, post-processing differences, or lossy compression can create ties or high seam scores.
That uncertainty is a reportable result, not something the tool hides with pixel blending.

See [ADR-0001](decisions/0001-evidence-first-offline-solver.md) for the design trade-off.
