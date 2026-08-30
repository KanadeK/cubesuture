from __future__ import annotations

from pathlib import Path

import pytest
from conftest import infer_document, locked_document, write_manifest
from PIL import Image

from cubesuture import solver
from cubesuture.imageops import apply_transform
from cubesuture.manifest import load_manifest
from cubesuture.model import SLOT_ORDER, EdgeSamples, Transform
from cubesuture.solver import solve


def test_recovers_scrambled_face_placement_and_rotation(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    scramble = {
        "front": Transform(),
        "right": Transform(rotation=90),
        "back": Transform(rotation=180),
        "left": Transform(rotation=270),
        "up": Transform(rotation=90),
        "down": Transform(),
    }
    expected_correction = {
        "front": 0,
        "right": 270,
        "back": 180,
        "left": 90,
        "up": 270,
        "down": 0,
    }
    for slot, transform in scramble.items():
        source = Image.open(continuous_cube[slot])
        apply_transform(source, transform).save(continuous_cube[slot])

    result = solve(
        load_manifest(write_manifest(tmp_path, infer_document(continuous_cube))),
        allow_mirror=False,
        max_seam_score=0.01,
        min_confidence_gap=0.001,
    )

    assert result.status == "pass"
    assert not result.findings
    assert result.total_score == pytest.approx(0)
    assert len(result.seams) == 12
    assert result.confidence_gap is not None and result.confidence_gap > 0
    assignments = {assignment.slot: assignment for assignment in result.assignments}
    assert tuple(assignments) == SLOT_ORDER
    for slot in SLOT_ORDER:
        assert assignments[slot].face_id == f"id-{slot}"
        assert assignments[slot].transform.rotation == expected_correction[slot]
        assert assignments[slot].transform.mirror is False


def test_marks_flat_faces_as_ambiguous(tmp_path: Path) -> None:
    paths: dict[str, Path] = {}
    for slot in SLOT_ORDER:
        path = tmp_path / f"{slot}.png"
        Image.new("RGB", (4, 4), "black").save(path)
        paths[slot] = path

    result = solve(
        load_manifest(write_manifest(tmp_path, infer_document(paths))),
        allow_mirror=False,
        max_seam_score=0.01,
        min_confidence_gap=0.001,
    )

    assert result.status == "review"
    assert result.confidence_gap == pytest.approx(0)
    assert [finding.code for finding in result.findings] == ["ambiguous-solution"]


def test_recovers_a_mirrored_face_when_mirror_search_is_enabled(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    with Image.open(continuous_cube["right"]) as source:
        apply_transform(source, Transform(mirror=True)).save(continuous_cube["right"])

    result = solve(
        load_manifest(write_manifest(tmp_path, infer_document(continuous_cube))),
        allow_mirror=True,
        max_seam_score=0.01,
        min_confidence_gap=0.001,
    )

    assignments = {assignment.slot: assignment for assignment in result.assignments}
    assert result.status == "pass"
    assert result.total_score == pytest.approx(0)
    assert assignments["right"].face_id == "id-right"
    assert assignments["right"].transform == Transform(mirror=True)


def test_scores_locked_layout_and_reports_bad_seams(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    Image.new("RGB", (5, 5), "white").save(continuous_cube["right"])

    result = solve(
        load_manifest(write_manifest(tmp_path, locked_document(continuous_cube))),
        allow_mirror=False,
        max_seam_score=0.01,
        min_confidence_gap=0.001,
    )

    assert result.status == "review"
    assert result.runner_up_score is None
    assert result.confidence_gap is None
    assert result.declared_layout_score == result.total_score
    assert [finding.code for finding in result.findings] == ["seam-threshold-exceeded"]
    assert result.max_seam_score > 0.01


def test_infer_reuses_precomputed_edge_pair_costs(
    continuous_cube: dict[str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = 0
    original = solver.normalized_edge_error

    def counted(left: EdgeSamples, right: EdgeSamples, reverse_right: bool) -> float:
        nonlocal calls
        calls += 1
        return original(left, right, reverse_right)

    monkeypatch.setattr(solver, "normalized_edge_error", counted)
    solve(
        load_manifest(write_manifest(tmp_path, infer_document(continuous_cube))),
        allow_mirror=False,
        max_seam_score=0.01,
        min_confidence_gap=0.001,
    )

    assert calls < 10_000
