from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import infer_document, locked_document, write_manifest
from PIL import Image

from cubesuture.cli import main
from cubesuture.imageops import apply_transform
from cubesuture.model import SLOT_ORDER, Transform


def test_validate_reports_mode_face_count_and_dimensions(
    continuous_cube: dict[str, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    manifest_path = write_manifest(tmp_path, infer_document(continuous_cube))

    exit_code = main(["validate", str(manifest_path)])

    assert exit_code == 0
    assert capsys.readouterr().out == "valid infer cubemap: 6 faces, 5x5 pixels\n"


def test_solve_writes_deterministic_reports_and_repaired_faces(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    with Image.open(continuous_cube["right"]) as source:
        canonical_right = source.tobytes()
        apply_transform(source, Transform(rotation=90)).save(continuous_cube["right"])
    document = locked_document(continuous_cube)
    right = next(face for face in document["faces"] if face["slot"] == "right")
    right["rotation"] = 270
    manifest_path = write_manifest(tmp_path, document)
    first_output = tmp_path / "first"
    second_output = tmp_path / "second"

    first_exit = main(
        [
            "solve",
            str(manifest_path),
            "--output",
            str(first_output),
            "--emit-faces",
            "--max-seam-score",
            "0.01",
        ]
    )
    second_exit = main(
        [
            "solve",
            str(manifest_path),
            "--output",
            str(second_output),
            "--emit-faces",
            "--max-seam-score",
            "0.01",
        ]
    )

    assert first_exit == second_exit == 0
    assert (first_output / "report.json").read_bytes() == (
        second_output / "report.json"
    ).read_bytes()
    report_text = (first_output / "report.json").read_text(encoding="utf-8")
    report = json.loads(report_text)
    assert report["schema"] == "cubesuture.report.v1"
    assert report["status"] == "pass"
    assert [assignment["slot"] for assignment in report["assignments"]] == list(SLOT_ORDER)
    assert len(report["seams"]) == 12
    assert str(tmp_path) not in report_text
    with Image.open(first_output / "faces" / "right.png") as repaired_right:
        assert repaired_right.tobytes() == canonical_right
    assert sorted(path.name for path in (first_output / "faces").iterdir()) == [
        "back.png",
        "down.png",
        "front.png",
        "left.png",
        "right.png",
        "up.png",
    ]


def test_html_is_script_free_self_contained_and_escapes_face_ids(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    document = locked_document(continuous_cube)
    document["faces"][0]["id"] = '<script>alert("cube")</script>'
    manifest_path = write_manifest(tmp_path, document)
    output = tmp_path / "escaped"

    exit_code = main(["solve", str(manifest_path), "--output", str(output)])

    assert exit_code == 0
    html = (output / "report.html").read_text(encoding="utf-8")
    assert "<script" not in html.lower()
    assert "&lt;script&gt;alert(&quot;cube&quot;)&lt;/script&gt;" in html
    assert "data:image/png;base64," in html
    assert "http://" not in html and "https://" not in html


def test_review_result_uses_exit_one_and_keeps_per_seam_evidence(tmp_path: Path) -> None:
    paths: dict[str, Path] = {}
    for slot in SLOT_ORDER:
        path = tmp_path / f"{slot}.png"
        Image.new("RGB", (4, 4), "black").save(path)
        paths[slot] = path
    manifest_path = write_manifest(tmp_path, infer_document(paths))
    output = tmp_path / "review"

    exit_code = main(
        [
            "solve",
            str(manifest_path),
            "--output",
            str(output),
            "--min-confidence-gap",
            "0.001",
        ]
    )

    assert exit_code == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "review"
    assert [finding["code"] for finding in report["findings"]] == ["ambiguous-solution"]
    assert len(report["seams"]) == 12


def test_existing_output_is_not_modified(
    continuous_cube: dict[str, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    manifest_path = write_manifest(tmp_path, locked_document(continuous_cube))
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_text("unchanged", encoding="utf-8")

    exit_code = main(["solve", str(manifest_path), "--output", str(output)])

    assert exit_code == 2
    assert sentinel.read_text(encoding="utf-8") == "unchanged"
    assert not (output / "report.json").exists()
    assert "output path already exists" in capsys.readouterr().err


def test_invalid_manifest_uses_exit_two_and_creates_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    manifest_path = tmp_path / "invalid.json"
    manifest_path.write_text("not json", encoding="utf-8")
    output = tmp_path / "missing"

    exit_code = main(["solve", str(manifest_path), "--output", str(output)])

    assert exit_code == 2
    assert not output.exists()
    assert "manifest is not valid JSON" in capsys.readouterr().err
