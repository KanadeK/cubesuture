from __future__ import annotations

import base64
import json
from html import escape
from io import BytesIO
from pathlib import Path

from PIL import Image

from cubesuture import __version__
from cubesuture.imageops import apply_transform
from cubesuture.model import SolveResult, ValidatedManifest


class OutputError(ValueError):
    """A requested output path could not be used safely."""


def report_document(result: SolveResult) -> dict[str, object]:
    return {
        "schema": "cubesuture.report.v1",
        "tool_version": __version__,
        "mode": result.mode,
        "status": result.status,
        "policy": {
            "max_seam_score": result.max_seam_score_threshold,
            "min_confidence_gap": result.min_confidence_gap,
        },
        "orientation": {
            "absolute_is_arbitrary": result.absolute_orientation_arbitrary,
            "caveat": (
                "No anchor was provided; absolute world orientation is arbitrary."
                if result.absolute_orientation_arbitrary
                else "The anchor or locked layout defines the reported orientation."
            ),
        },
        "assignments": [
            {
                "face_id": assignment.face_id,
                "file": assignment.file,
                "slot": assignment.slot,
                "rotation": assignment.transform.rotation,
                "mirror": assignment.transform.mirror,
            }
            for assignment in result.assignments
        ],
        "scores": {
            "total": result.total_score,
            "mean": result.mean_seam_score,
            "maximum": result.max_seam_score,
            "runner_up": result.runner_up_score,
            "confidence_gap": result.confidence_gap,
            "declared_layout": result.declared_layout_score,
        },
        "seams": [
            {
                "left_slot": seam.left_slot,
                "left_edge": seam.left_edge,
                "right_slot": seam.right_slot,
                "right_edge": seam.right_edge,
                "reverse_right": seam.reverse_right,
                "score": seam.score,
                "sample_count": seam.sample_count,
            }
            for seam in result.seams
        ],
        "findings": [
            {
                "code": finding.code,
                "message": finding.message,
                "repair": finding.repair,
            }
            for finding in result.findings
        ],
    }


def _preview(image: Image.Image) -> str:
    image.thumbnail((240, 240), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def render_html(manifest: ValidatedManifest, result: SolveResult) -> str:
    faces = {face.face_id: face for face in manifest.faces}
    cards: list[str] = []
    for assignment in result.assignments:
        source = faces[assignment.face_id]
        preview = _preview(apply_transform(source.image, assignment.transform))
        face_id = escape(assignment.face_id, quote=True)
        file_name = escape(assignment.file, quote=True)
        cards.append(
            f'<article class="face"><h3>{escape(assignment.slot)}</h3>'
            f'<img src="data:image/png;base64,{preview}" alt="{face_id}">'
            f'<p><strong>Source:</strong> {face_id}</p>'
            f'<p><strong>File:</strong> {file_name}</p>'
            f'<p><strong>Transform:</strong> {assignment.transform.rotation}° clockwise, '
            f'mirror={str(assignment.transform.mirror).lower()}</p></article>'
        )
    seam_rows = "".join(
        "<tr>"
        f"<td>{escape(seam.left_slot)}.{escape(seam.left_edge)}</td>"
        f"<td>{escape(seam.right_slot)}.{escape(seam.right_edge)}</td>"
        f"<td>{str(seam.reverse_right).lower()}</td>"
        f"<td>{seam.score:.8f}</td>"
        f"<td>{seam.sample_count}</td>"
        "</tr>"
        for seam in result.seams
    )
    findings = (
        "".join(
            f'<li><strong>{escape(finding.code)}</strong>: {escape(finding.message)} '
            f'<span>{escape(finding.repair)}</span></li>'
            for finding in result.findings
        )
        or "<li>None.</li>"
    )
    caveat = (
        "No anchor was provided; absolute world orientation is arbitrary."
        if result.absolute_orientation_arbitrary
        else "The anchor or locked layout defines the reported orientation."
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy"
      content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>CubeSuture report</title>
<style>
body{{
  font:16px/1.5 system-ui,sans-serif;max-width:1120px;margin:auto;padding:2rem;
  color:#17212b;background:#f5f7fa
}}
h1,h2,h3{{line-height:1.2}} .status{{font-weight:700;text-transform:uppercase}}
.faces{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}}
.face{{background:white;border:1px solid #ccd4dd;border-radius:10px;padding:1rem}}
.face img{{display:block;width:100%;height:auto;image-rendering:auto}}
table{{width:100%;border-collapse:collapse;background:white}}
th,td{{padding:.55rem;border:1px solid #ccd4dd;text-align:left}}
code{{font-family:ui-monospace,monospace}} span{{display:block;color:#455464}}
</style>
</head>
<body>
<main>
<h1>CubeSuture report</h1>
<p class="status">Status: {escape(result.status)}</p>
<p>{escape(caveat)}</p>
<p>Total seam score: <code>{result.total_score:.8f}</code>;
maximum: <code>{result.max_seam_score:.8f}</code>.</p>
<h2>Assignments</h2><section class="faces">{''.join(cards)}</section>
<h2>Findings</h2><ul>{findings}</ul>
<h2>Seams</h2>
<table><thead><tr><th>Left</th><th>Right</th><th>Reverse right</th>
<th>Score</th><th>Samples</th></tr></thead>
<tbody>{seam_rows}</tbody></table>
</main>
</body>
</html>
"""


def write_outputs(
    output: Path,
    manifest: ValidatedManifest,
    result: SolveResult,
    *,
    emit_faces: bool,
) -> None:
    json_text = json.dumps(
        report_document(result), ensure_ascii=False, indent=2, sort_keys=True
    ) + "\n"
    html_text = render_html(manifest, result)
    try:
        output.mkdir(parents=True, exist_ok=False)
    except FileExistsError as error:
        raise OutputError(f"output path already exists: {output}") from error
    except OSError as error:
        raise OutputError(f"output path cannot be created: {error}") from error
    try:
        (output / "report.json").write_text(json_text, encoding="utf-8", newline="\n")
        (output / "report.html").write_text(html_text, encoding="utf-8", newline="\n")
        if emit_faces:
            faces_directory = output / "faces"
            faces_directory.mkdir()
            faces = {face.face_id: face for face in manifest.faces}
            for assignment in result.assignments:
                transformed = apply_transform(
                    faces[assignment.face_id].image, assignment.transform
                )
                transformed.save(faces_directory / f"{assignment.slot}.png", format="PNG")
    except OSError as error:
        raise OutputError(f"output could not be written: {error}") from error
