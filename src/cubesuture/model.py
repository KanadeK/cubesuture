from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image

Slot = Literal["front", "right", "back", "left", "up", "down"]
Edge = Literal["top", "right", "bottom", "left"]
Rotation = Literal[0, 90, 180, 270]
Mode = Literal["infer", "locked"]
Status = Literal["pass", "review"]

SLOT_ORDER: tuple[Slot, ...] = (
    "front",
    "right",
    "back",
    "left",
    "up",
    "down",
)
EDGE_ORDER: tuple[Edge, ...] = ("top", "right", "bottom", "left")


@dataclass(frozen=True, slots=True)
class Transform:
    rotation: Rotation = 0
    mirror: bool = False


@dataclass(frozen=True, slots=True)
class EdgeSamples:
    values: tuple[int, ...]
    sample_count: int


@dataclass(frozen=True, slots=True)
class Anchor:
    face_id: str
    slot: Slot


@dataclass(frozen=True, slots=True)
class ValidatedFace:
    face_id: str
    file: str
    source_path: Path
    image: Image.Image
    slot: Slot | None = None
    transform: Transform = Transform()


@dataclass(frozen=True, slots=True)
class ValidatedManifest:
    mode: Mode
    faces: tuple[ValidatedFace, ...]
    anchor: Anchor | None


@dataclass(frozen=True, slots=True)
class Assignment:
    face_id: str
    file: str
    slot: Slot
    transform: Transform


@dataclass(frozen=True, slots=True)
class SeamScore:
    left_slot: Slot
    left_edge: Edge
    right_slot: Slot
    right_edge: Edge
    reverse_right: bool
    score: float
    sample_count: int


@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    message: str
    repair: str


@dataclass(frozen=True, slots=True)
class SolveResult:
    mode: Mode
    status: Status
    assignments: tuple[Assignment, ...]
    seams: tuple[SeamScore, ...]
    total_score: float
    mean_seam_score: float
    max_seam_score: float
    runner_up_score: float | None
    confidence_gap: float | None
    declared_layout_score: float | None
    findings: tuple[Finding, ...]
    max_seam_score_threshold: float
    min_confidence_gap: float
    absolute_orientation_arbitrary: bool
