from __future__ import annotations

import json
from json import JSONDecodeError
from pathlib import Path
from typing import cast

from PIL import Image, UnidentifiedImageError

from cubesuture.model import (
    SLOT_ORDER,
    Anchor,
    Mode,
    Rotation,
    Slot,
    Transform,
    ValidatedFace,
    ValidatedManifest,
)

MAX_MANIFEST_BYTES = 1_048_576
MAX_FACE_PIXELS = 64_000_000
SUPPORTED_FORMATS = frozenset({"PNG", "JPEG", "WEBP"})


class InputError(ValueError):
    """A user-controlled manifest or image failed validation."""


def _object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise InputError(f"{label} must be an object")
    return cast(dict[str, object], value)


def _reject_unknown(document: dict[str, object], allowed: set[str], label: str) -> None:
    unknown = sorted(set(document) - allowed)
    if unknown:
        raise InputError(f"{label} has unknown field '{unknown[0]}'")


def _string(document: dict[str, object], key: str, label: str) -> str:
    value = document.get(key)
    if not isinstance(value, str) or not value:
        raise InputError(f"{label}.{key} must be a non-empty string")
    return value


def _slot(value: object, label: str) -> Slot:
    if value not in SLOT_ORDER:
        raise InputError(f"{label} must be one of {', '.join(SLOT_ORDER)}")
    return value


def _rotation(value: object, label: str) -> Rotation:
    if type(value) is not int or value not in (0, 90, 180, 270):
        raise InputError(f"{label} must be 0, 90, 180, or 270")
    return cast(Rotation, value)


def _load_image(path: Path, face_id: str) -> Image.Image:
    if not path.is_file():
        raise InputError(f"face '{face_id}' file does not exist or is not a regular file")
    try:
        with Image.open(path) as opened:
            if opened.format not in SUPPORTED_FORMATS:
                raise InputError(f"face '{face_id}' must be PNG, JPEG, or WebP")
            width, height = opened.size
            if width != height:
                raise InputError(f"face '{face_id}' must be square")
            if width < 4:
                raise InputError(f"face '{face_id}' must be at least 4x4 pixels")
            if width * height > MAX_FACE_PIXELS:
                raise InputError(f"face '{face_id}' exceeds the 64 megapixel limit")
            opened.load()
            return opened.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InputError(f"face '{face_id}' is not a readable supported image: {error}") from error


def _read_document(path: Path) -> dict[str, object]:
    try:
        if not path.is_file():
            raise InputError("manifest does not exist or is not a regular file")
        if path.stat().st_size > MAX_MANIFEST_BYTES:
            raise InputError("manifest exceeds the 1 MiB limit")
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError("manifest is not valid UTF-8") from error
    except OSError as error:
        raise InputError(f"manifest is not readable: {error}") from error
    try:
        return _object(json.loads(text), "manifest")
    except JSONDecodeError as error:
        raise InputError(f"manifest is not valid JSON: {error.msg}") from error


def load_manifest(path: str | Path) -> ValidatedManifest:
    manifest_path = Path(path)
    document = _read_document(manifest_path)
    _reject_unknown(document, {"schema_version", "mode", "faces", "anchor"}, "manifest")

    if document.get("schema_version") != 1 or type(document.get("schema_version")) is not int:
        raise InputError("manifest.schema_version must be 1")
    mode_value = document.get("mode")
    if mode_value not in ("infer", "locked"):
        raise InputError("manifest.mode must be 'infer' or 'locked'")
    mode: Mode = mode_value
    faces_value = document.get("faces")
    if not isinstance(faces_value, list) or len(faces_value) != 6:
        raise InputError("manifest.faces must contain exactly six faces")

    faces: list[ValidatedFace] = []
    resolved_paths: list[Path] = []
    for index, raw_face in enumerate(faces_value):
        label = f"manifest.faces[{index}]"
        face = _object(raw_face, label)
        allowed = (
            {"id", "file"}
            if mode == "infer"
            else {
                "id",
                "file",
                "slot",
                "rotation",
                "mirror",
            }
        )
        _reject_unknown(face, allowed, label)
        face_id = _string(face, "id", label)
        file_value = _string(face, "file", label)
        supplied_path = Path(file_value)
        source_path = (
            supplied_path if supplied_path.is_absolute() else manifest_path.parent / supplied_path
        ).resolve()
        slot: Slot | None = None
        transform = Transform()
        if mode == "locked":
            slot = _slot(face.get("slot"), f"{label}.slot")
            rotation = _rotation(face.get("rotation", 0), f"{label}.rotation")
            mirror_value = face.get("mirror", False)
            if type(mirror_value) is not bool:
                raise InputError(f"{label}.mirror must be a boolean")
            transform = Transform(rotation=rotation, mirror=mirror_value)
        faces.append(
            ValidatedFace(
                face_id=face_id,
                file=supplied_path.name if supplied_path.is_absolute() else file_value,
                source_path=source_path,
                image=_load_image(source_path, face_id),
                slot=slot,
                transform=transform,
            )
        )
        resolved_paths.append(source_path)

    if len({face.face_id for face in faces}) != 6:
        raise InputError("face IDs must be unique")
    if len(set(resolved_paths)) != 6:
        raise InputError("face files must be unique")
    dimensions = {face.image.size for face in faces}
    if len(dimensions) != 1:
        raise InputError("all faces must have the same dimensions")

    anchor: Anchor | None = None
    if mode == "infer" and "anchor" in document:
        anchor_document = _object(document["anchor"], "manifest.anchor")
        _reject_unknown(anchor_document, {"face_id", "slot"}, "manifest.anchor")
        anchor_face_id = _string(anchor_document, "face_id", "manifest.anchor")
        if anchor_face_id not in {face.face_id for face in faces}:
            raise InputError("anchor face_id must name a face")
        anchor = Anchor(
            face_id=anchor_face_id,
            slot=_slot(anchor_document.get("slot"), "manifest.anchor.slot"),
        )
    elif mode == "locked" and "anchor" in document:
        raise InputError("manifest.anchor is only valid in infer mode")

    if mode == "locked" and {face.slot for face in faces} != set(SLOT_ORDER):
        raise InputError("locked faces must use every slot exactly once")
    return ValidatedManifest(mode=mode, faces=tuple(faces), anchor=anchor)
