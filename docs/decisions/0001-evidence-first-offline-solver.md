# ADR-0001: Use an evidence-first offline solver

## Status

Accepted

## Date

2026-08-30

## Context

Users can possess six valid cubemap images while their filenames, face positions, and rotations
are unreliable. A preview-only application still leaves the user to guess. A converter assumes
the layout is already known. An automatic tool that silently emits files would hide ambiguity
and could make a confidently wrong asset look authoritative.

The first release must be useful without a server, GPU, engine editor, or model download. It must
also avoid claiming that pixels reveal an absolute compass direction.

## Decision

Use a deterministic, exhaustive search over the bounded six-face state space. Score all 12
canonical RGB edges, retain the best and runner-up candidates, and treat confidence and worst
seam limits as explicit policy. Emit evidence before optional transformed copies. Keep inputs
immutable and outputs create-only.

Require an explicit anchor when semantic absolute orientation matters. Without one, fix a stable
face only to remove equivalent search rotations and mark the reported orientation arbitrary.

## Alternatives considered

### Manual visual editor

Useful for subjective inspection, but cannot provide reproducible automation, a confidence gap,
or a stable machine-readable audit. Rejected as the authoritative v0.1 path.

### Filename conventions

Fast when names are trusted, but the product exists specifically because exported, generated,
or inherited names are often wrong. Rejected as evidence; IDs remain labels only.

### Learned image model

Could recognize semantic sky directions, but adds model/network/GPU cost and still cannot prove
the source's intended coordinate convention. Rejected for the offline first release.

### Seam blending during repair

Can hide visible discontinuity but changes source evidence and makes a poor assignment appear
better. Rejected; CubeSuture reports defects and only reorients lossless copies.

## Consequences

- The result is reproducible, inspectable, and CI-friendly.
- Flat or repeated edges correctly produce a review outcome instead of fabricated certainty.
- Search cost is bounded but `--allow-mirror` is materially slower than rotation-only search.
- RGB edge continuity is evidence of self-consistency, not a rendering guarantee or semantic
  proof of world direction.
- Projection conversion, HDR, filtering, and blending remain separate tools and future decisions.
