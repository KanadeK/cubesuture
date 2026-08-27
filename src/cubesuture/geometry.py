from __future__ import annotations

from dataclasses import dataclass

from cubesuture.model import EDGE_ORDER, SLOT_ORDER, Edge, Slot

Vector = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Seam:
    left_slot: Slot
    left_edge: Edge
    right_slot: Slot
    right_edge: Edge
    reverse_right: bool


_BASES: dict[Slot, tuple[Vector, Vector, Vector]] = {
    "front": ((0, 0, 1), (1, 0, 0), (0, -1, 0)),
    "right": ((1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "back": ((0, 0, -1), (-1, 0, 0), (0, -1, 0)),
    "left": ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, -1)),
}


def _combine(normal: Vector, horizontal: Vector, vertical: Vector, x: int, y: int) -> Vector:
    return tuple(
        normal[index] + x * horizontal[index] + y * vertical[index]
        for index in range(3)
    )  # type: ignore[return-value]


def edge_endpoints(slot: Slot, edge: Edge) -> tuple[Vector, Vector]:
    normal, horizontal, vertical = _BASES[slot]
    corners = {
        "top": ((-1, -1), (1, -1)),
        "right": ((1, -1), (1, 1)),
        "bottom": ((-1, 1), (1, 1)),
        "left": ((-1, -1), (-1, 1)),
    }
    start, end = corners[edge]
    return (
        _combine(normal, horizontal, vertical, *start),
        _combine(normal, horizontal, vertical, *end),
    )


def canonical_seams() -> tuple[Seam, ...]:
    grouped: dict[frozenset[Vector], list[tuple[Slot, Edge, tuple[Vector, Vector]]]] = {}
    for slot in SLOT_ORDER:
        for edge in EDGE_ORDER:
            endpoints = edge_endpoints(slot, edge)
            grouped.setdefault(frozenset(endpoints), []).append((slot, edge, endpoints))

    seams: list[Seam] = []
    for pair in grouped.values():
        if len(pair) != 2:
            raise RuntimeError("cubemap geometry must pair every edge exactly once")
        left, right = pair
        seams.append(
            Seam(
                left_slot=left[0],
                left_edge=left[1],
                right_slot=right[0],
                right_edge=right[1],
                reverse_right=left[2] == tuple(reversed(right[2])),
            )
        )
    return tuple(seams)

