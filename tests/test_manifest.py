from __future__ import annotations

from pathlib import Path

import pytest
from conftest import infer_document, locked_document, write_manifest
from PIL import Image

from cubesuture.manifest import InputError, load_manifest
from cubesuture.model import SLOT_ORDER


def test_loads_infer_manifest_relative_to_its_directory(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    manifest = load_manifest(write_manifest(tmp_path, infer_document(continuous_cube)))

    assert manifest.mode == "infer"
    assert [face.face_id for face in manifest.faces] == [
        "id-back",
        "id-down",
        "id-front",
        "id-left",
        "id-right",
        "id-up",
    ]
    assert manifest.anchor is not None
    assert manifest.anchor.face_id == "id-front"
    assert all(face.image.size == (5, 5) for face in manifest.faces)


def test_loads_locked_slots_and_transforms(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    manifest = load_manifest(write_manifest(tmp_path, locked_document(continuous_cube)))

    assert manifest.mode == "locked"
    assert tuple(face.slot for face in manifest.faces) == SLOT_ORDER
    assert all(
        face.transform.rotation == 0 and not face.transform.mirror for face in manifest.faces
    )


def test_absolute_input_path_is_sanitized_in_validated_manifest(
    continuous_cube: dict[str, Path], tmp_path: Path
) -> None:
    document = infer_document(continuous_cube)
    document["faces"][0]["file"] = str(continuous_cube["back"])

    manifest = load_manifest(write_manifest(tmp_path, document))

    assert manifest.faces[0].file == "back.png"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (
            lambda document: document["faces"][0].update({"mirror": "false"}),
            "mirror must be a boolean",
        ),
        (
            lambda document: document.update({"anchor": {"face_id": "id-front", "slot": "front"}}),
            "anchor is only valid in infer mode",
        ),
        (
            lambda document: document["faces"][1].update({"slot": "front"}),
            "locked faces must use every slot exactly once",
        ),
    ],
)
def test_rejects_locked_manifest_contract_violations(
    continuous_cube: dict[str, Path], tmp_path: Path, mutate: object, message: str
) -> None:
    document = locked_document(continuous_cube)
    mutate(document)  # type: ignore[operator]

    with pytest.raises(InputError, match=message):
        load_manifest(write_manifest(tmp_path, document))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda document: document.update({"mdoe": "infer"}), "unknown field 'mdoe'"),
        (
            lambda document: document["faces"][1].update({"id": "id-back"}),
            "face IDs must be unique",
        ),
        (
            lambda document: document["anchor"].update({"face_id": "missing"}),
            "anchor face_id must name a face",
        ),
    ],
)
def test_rejects_manifest_contract_violations(
    continuous_cube: dict[str, Path], tmp_path: Path, mutate: object, message: str
) -> None:
    document = infer_document(continuous_cube)
    mutate(document)  # type: ignore[operator]

    with pytest.raises(InputError, match=message):
        load_manifest(write_manifest(tmp_path, document))


def test_rejects_non_square_image(continuous_cube: dict[str, Path], tmp_path: Path) -> None:
    Image.new("RGB", (5, 4)).save(continuous_cube["right"])

    with pytest.raises(InputError, match="square"):
        load_manifest(write_manifest(tmp_path, infer_document(continuous_cube)))


def test_rejects_mismatched_face_sizes(continuous_cube: dict[str, Path], tmp_path: Path) -> None:
    Image.new("RGB", (6, 6)).save(continuous_cube["right"])

    with pytest.raises(InputError, match="same dimensions"):
        load_manifest(write_manifest(tmp_path, infer_document(continuous_cube)))


def test_rejects_manifest_that_is_not_utf8(tmp_path: Path) -> None:
    manifest_path = tmp_path / "cube.json"
    manifest_path.write_bytes(b"\xff")

    with pytest.raises(InputError, match="manifest is not valid UTF-8"):
        load_manifest(manifest_path)
