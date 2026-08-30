# Troubleshooting and repair flow

Start with the exit code. Do not delete or edit source images during diagnosis.

## Exit 2: input or output boundary failed

1. Read the single `cubesuture: error:` line.
2. Run validation alone:

   ```console
   cubesuture validate path/to/manifest.json
   ```

3. Correct the named boundary problem.
4. Retry `solve` with a new output directory.

Common repairs:

| Error contains | Repair |
| --- | --- |
| `not valid UTF-8` | Save the manifest as UTF-8 text, then validate it again |
| `unknown field` | Correct the spelling or remove the unsupported field; do not rely on it being ignored |
| `exactly six faces` | Supply six manifest entries |
| `IDs must be unique` | Give every logical face a distinct `id` |
| `files must be unique` | Point every entry at a different image |
| `does not exist or is not a regular file` | Fix the path relative to the manifest and confirm it names a file |
| `must be square` / `same dimensions` | Export six equal-size square faces from the same cubemap source |
| `must be PNG, JPEG, or WebP` | Convert the input to a supported 8-bit format; HDR/EXR is outside v0.1 |
| `output path already exists` | Choose a new output path; CubeSuture never overwrites prior evidence |

If a write fails after the new output directory was created, inspect the OS error, remove only
that incomplete output directory after confirming its exact path, fix disk space/permissions,
and retry with a fresh directory. Never remove the source-image directory.

## Exit 1: valid input needs review

Exit `1` is a completed audit, not a crash. Open `report.html` or inspect `findings` and `seams`
in `report.json`.

### `ambiguous-solution`

The best and runner-up total scores are closer than `--min-confidence-gap`.

Repair order:

1. Add an anchor only when one face and its intended slot are genuinely known.
2. Inspect repeated, flat, or symmetric edge content; those pixels may not distinguish layouts.
3. If the source might contain mirrored faces, retry once with `--allow-mirror` and a new output.
4. Lower the confidence threshold only when your downstream workflow accepts that uncertainty;
   record the chosen policy with the resulting report.

### `seam-threshold-exceeded`

At least one of the 12 seam scores exceeds `--max-seam-score`.

Repair order:

1. Sort the JSON seam records by `score` and inspect the highest pair in the HTML report.
2. Confirm both images came from the same cube and were cropped to the exact face boundary.
3. Check whether either source was independently resized, color-adjusted, or lossily compressed.
4. Correct the source export or selection, then solve into a new directory.
5. Relax the threshold only if a measured downstream renderer test accepts that seam.

CubeSuture deliberately does not paint across the seam.

## The layout is self-consistent but points the wrong way

This is expected when `orientation.absolute_is_arbitrary` is `true`. Pixels do not identify the
intended world compass. Add a trusted `anchor` and solve again. Engine-specific flipping or face
naming may still be required because v0.1 emits a neutral right-handed convention, not an engine
preset.

## A second run refuses the previous output path

Outputs are immutable by design. Use a run-specific name such as `build/audit-02`. If you choose
to remove an old run, first confirm it is the CubeSuture output you intend to discard; never point
a recursive delete at the repository root or source directory.

## The full developer gate fails

Run the first failing command printed by `scripts/check.py` directly. Fix that root cause and then
rerun the full gate. Typical environment repairs are:

```console
uv sync --dev --locked
uv run python scripts/check.py
```

If the isolated-install stage fails, remove only the gate's reported temporary environment and
retry. If dependency audit reports a vulnerability, update the affected direct dependency and
lockfile, run the full gate, and review behavior before release. Do not suppress the audit result.
