from __future__ import annotations

from cubesuture.geometry import canonical_seams, edge_endpoints
from cubesuture.model import EDGE_ORDER, SLOT_ORDER


def test_canonical_cube_has_twelve_seams_and_uses_every_edge_once() -> None:
    seams = canonical_seams()

    used = [
        (slot, edge)
        for seam in seams
        for slot, edge in (
            (seam.left_slot, seam.left_edge),
            (seam.right_slot, seam.right_edge),
        )
    ]

    assert len(seams) == 12
    assert len(set(used)) == 24
    assert set(used) == {(slot, edge) for slot in SLOT_ORDER for edge in EDGE_ORDER}


def test_each_seam_joins_the_same_world_space_corners() -> None:
    for seam in canonical_seams():
        left = edge_endpoints(seam.left_slot, seam.left_edge)
        right = edge_endpoints(seam.right_slot, seam.right_edge)

        assert set(left) == set(right)
        assert seam.reverse_right is (left == tuple(reversed(right)))


def test_front_face_neighbors_match_the_neutral_cube_contract() -> None:
    actual = {
        frozenset(
            {
                (seam.left_slot, seam.left_edge),
                (seam.right_slot, seam.right_edge),
            }
        )
        for seam in canonical_seams()
    }

    assert frozenset({("front", "top"), ("up", "bottom")}) in actual
    assert frozenset({("front", "right"), ("right", "left")}) in actual
    assert frozenset({("front", "bottom"), ("down", "top")}) in actual
    assert frozenset({("front", "left"), ("left", "right")}) in actual

