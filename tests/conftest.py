from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from cubesuture.model import SLOT_ORDER, Slot

_BASES = {
    "front": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "right": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "back": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "left": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}


def directional_face(slot: Slot, size: int = 5) -> Image.Image:
    normal, horizontal, vertical = _BASES[slot]
    pixels: list[int] = []
    for row in range(size):
        y = -1 + 2 * row / (size - 1)
        for column in range(size):
            x = -1 + 2 * column / (size - 1)
            vector = (
                normal[index] + x * horizontal[index] + y * vertical[index] for index in range(3)
            )
            pixels.extend(round((component + 1) * 127.5) for component in vector)
    return Image.frombytes("RGB", (size, size), bytes(pixels))


@pytest.fixture
def continuous_cube(tmp_path: Path) -> dict[Slot, Path]:
    paths: dict[Slot, Path] = {}
    for slot in SLOT_ORDER:
        path = tmp_path / f"{slot}.png"
        directional_face(slot).save(path)
        paths[slot] = path
    return paths


def write_manifest(directory: Path, document: object) -> Path:
    path = directory / "cube.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def infer_document(paths: dict[Slot, Path]) -> dict[str, object]:
    return {
        "schema_version": 1,
        "mode": "infer",
        "faces": [
            {"id": f"id-{slot}", "file": paths[slot].name}
            for slot in ("back", "down", "front", "left", "right", "up")
        ],
        "anchor": {"face_id": "id-front", "slot": "front"},
    }


def locked_document(paths: dict[Slot, Path]) -> dict[str, object]:
    return {
        "schema_version": 1,
        "mode": "locked",
        "faces": [
            {
                "id": f"id-{slot}",
                "file": paths[slot].name,
                "slot": slot,
                "rotation": 0,
                "mirror": False,
            }
            for slot in SLOT_ORDER
        ],
    }


__all__ = [
    "continuous_cube",
    "directional_face",
    "infer_document",
    "locked_document",
    "write_manifest",
]
