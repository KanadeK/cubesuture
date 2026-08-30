from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

from cubesuture.imageops import apply_transform
from cubesuture.model import SLOT_ORDER, Slot, Transform

BASES = {
    "front": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "right": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "back": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "left": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}
FACE_IDS = {
    "front": "anchor-window",
    "right": "east-stripe",
    "back": "rear-grid",
    "left": "west-mark",
    "up": "zenith",
    "down": "nadir",
}
FILES = {
    "front": "a.png",
    "right": "b.png",
    "back": "c.png",
    "left": "d.png",
    "up": "e.png",
    "down": "f.png",
}
SCRAMBLE = {
    "front": Transform(),
    "right": Transform(rotation=90),
    "back": Transform(rotation=180),
    "left": Transform(rotation=270),
    "up": Transform(rotation=90),
    "down": Transform(),
}


def directional_face(slot: Slot, size: int = 32) -> Image.Image:
    normal, horizontal, vertical = BASES[slot]
    pixels: list[int] = []
    for row in range(size):
        y = -1 + 2 * row / (size - 1)
        for column in range(size):
            x = -1 + 2 * column / (size - 1)
            vector = (
                normal[index] + x * horizontal[index] + y * vertical[index]
                for index in range(3)
            )
            pixels.extend(round((component + 1) * 127.5) for component in vector)
    return Image.frombytes("RGB", (size, size), bytes(pixels))


def write_json(path: Path, document: object) -> None:
    path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def generate(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=False)
    scrambled = output / "scrambled"
    ambiguous = output / "ambiguous"
    invalid = output / "invalid"
    scrambled.mkdir()
    ambiguous.mkdir()
    invalid.mkdir()

    for slot in SLOT_ORDER:
        transformed = apply_transform(directional_face(slot), SCRAMBLE[slot])
        transformed.save(scrambled / FILES[slot], format="PNG")
    face_order = ("back", "down", "front", "left", "right", "up")
    write_json(
        scrambled / "manifest.json",
        {
            "schema_version": 1,
            "mode": "infer",
            "faces": [
                {"id": FACE_IDS[slot], "file": FILES[slot]} for slot in face_order
            ],
            "anchor": {"face_id": FACE_IDS["front"], "slot": "front"},
        },
    )

    for index, _slot in enumerate(SLOT_ORDER):
        Image.new("RGB", (16, 16), "black").save(ambiguous / f"{index}.png")
    write_json(
        ambiguous / "manifest.json",
        {
            "schema_version": 1,
            "mode": "infer",
            "faces": [
                {"id": f"flat-{slot}", "file": f"{index}.png"}
                for index, slot in enumerate(SLOT_ORDER)
            ],
            "anchor": {"face_id": "flat-front", "slot": "front"},
        },
    )
    write_json(
        invalid / "manifest.json",
        {"schema_version": 1, "mode": "infer", "mdoe": "infer", "faces": []},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CubeSuture's fictional examples.")
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    generate(arguments.output)


if __name__ == "__main__":
    main()
