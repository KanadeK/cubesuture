from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Slot = Literal["front", "right", "back", "left", "up", "down"]
Edge = Literal["top", "right", "bottom", "left"]
Rotation = Literal[0, 90, 180, 270]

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
