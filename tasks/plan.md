# Implementation plan: CubeSuture v0.1.0

## Overview

Build one offline path from six image files to a validated, solved, reviewable, and optionally repaired cubemap package. Risk is front-loaded: prove canonical seam geometry and deterministic recovery before reports or release automation.

## Architecture decisions

- Pillow is the single runtime dependency for bounded raster decoding and lossless PNG output.
- A neutral canonical cube plus an explicit anchor separates inferable continuity from unknowable absolute orientation.
- Edge distances are precomputed; a bounded deterministic search evaluates only six faces and eight transforms per face.
- Outputs are evidence artifacts, not silent edits: originals are immutable and output directories are create-only.

## Dependency graph

```text
canonical geometry + transform semantics
                |
        image edge signatures
                |
     manifest boundary validation
                |
       deterministic solver
                |
  JSON/HTML/repaired face outputs
                |
      CLI + examples + package
                |
           CI and Release
```

## Phases

1. Contract and geometry: types, 12 seams, transforms, edge scores.
2. Recovery path: boundary validation, locked/inferred search, evidence outcomes.
3. Evidence and repair: stable JSON, safe HTML, canonical PNG copies, examples and docs.
4. Release engineering: one full gate, Linux/Windows CI, tagged assets, remote checks and Gmail.

Checkpoints occur after core recovery, after the installed user path, and before tagging.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Wrong edge direction | Confidently wrong transforms | Generate one continuous direction-colored cube and assert every edge pair first |
| Symmetric/flat faces tie | False confidence | Report runner-up gap and return exit `1` below policy |
| Hostile images exhaust memory | Local denial of service | Pillow bomb protection plus 64-megapixel/equal-square bounds |
| Seamless result has arbitrary heading | Mislabelled import | Require/record anchor and state caveat in every report |
| Existing tools make it redundant | Low adoption | Keep the researched gap to automatic evidence-led recovery, not conversion/filtering |

## Open questions

None block v0.1. The user delegated product choice and full delivery, so `docs/spec.md` assumptions are approved unless redirected.

