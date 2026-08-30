from __future__ import annotations

import json
from pathlib import Path

import pytest

from cubesuture.cli import main
from cubesuture.model import SLOT_ORDER

ROOT = Path(__file__).parents[1]


def test_committed_scrambled_example_recovers_expected_layout(tmp_path: Path) -> None:
    output = tmp_path / "solved"

    exit_code = main(
        [
            "solve",
            str(ROOT / "examples" / "scrambled" / "manifest.json"),
            "--output",
            str(output),
            "--max-seam-score",
            "0.001",
            "--min-confidence-gap",
            "0.001",
        ]
    )

    assert exit_code == 0
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assignments = {assignment["slot"]: assignment for assignment in report["assignments"]}
    assert tuple(assignments) == SLOT_ORDER
    assert {slot: assignment["face_id"] for slot, assignment in assignments.items()} == {
        "front": "anchor-window",
        "right": "east-stripe",
        "back": "rear-grid",
        "left": "west-mark",
        "up": "zenith",
        "down": "nadir",
    }
    assert {slot: assignment["rotation"] for slot, assignment in assignments.items()} == {
        "front": 0,
        "right": 270,
        "back": 180,
        "left": 90,
        "up": 270,
        "down": 0,
    }
    assert report["scores"]["total"] == pytest.approx(0)


def test_committed_ambiguous_example_returns_review(tmp_path: Path) -> None:
    output = tmp_path / "review"

    exit_code = main(
        [
            "solve",
            str(ROOT / "examples" / "ambiguous" / "manifest.json"),
            "--output",
            str(output),
        ]
    )

    assert exit_code == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert [finding["code"] for finding in report["findings"]] == ["ambiguous-solution"]


def test_committed_invalid_example_fails_without_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "invalid-output"

    exit_code = main(
        [
            "solve",
            str(ROOT / "examples" / "invalid" / "manifest.json"),
            "--output",
            str(output),
        ]
    )

    assert exit_code == 2
    assert not output.exists()
    assert "unknown field 'mdoe'" in capsys.readouterr().err
