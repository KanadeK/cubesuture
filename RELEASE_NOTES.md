# CubeSuture v0.1.0

CubeSuture turns six scrambled cubemap faces into an auditable relative layout. The first release
ships a real offline solver, strict input validation, all 12 seam scores, best/runner-up confidence,
deterministic JSON, a script-free HTML report, and optional canonical PNG copies.

## Try it

Download the wheel and the example archive, extract the examples, then run:

```console
python -m pip install cubesuture-0.1.0-py3-none-any.whl
cubesuture solve cubesuture-examples-0.1.0/examples/scrambled/manifest.json \
  --output first-report \
  --emit-faces \
  --max-seam-score 0.001 \
  --min-confidence-gap 0.001
```

Expected result: exit `0` and `pass: wrote report to first-report`.

## Important limit

Without a trusted anchor, the tool recovers a self-consistent relative cube but cannot infer
absolute world direction from pixels alone. v0.1 handles 8-bit PNG/JPEG/WebP faces; HDR, projection
conversion, engine presets, filtering, and seam blending are intentionally out of scope.

See the bundled acceptance and troubleshooting documents for the complete contract and repair
flow.
