from __future__ import annotations

from itertools import permutations, product

from cubesuture.geometry import Seam, canonical_seams
from cubesuture.imageops import apply_transform, edge_samples, normalized_edge_error
from cubesuture.model import (
    EDGE_ORDER,
    SLOT_ORDER,
    Assignment,
    EdgeSamples,
    Finding,
    Rotation,
    SeamScore,
    Slot,
    SolveResult,
    Transform,
    ValidatedFace,
    ValidatedManifest,
)

_ROTATIONS: tuple[Rotation, ...] = (0, 90, 180, 270)
_TRANSFORMS = tuple(
    Transform(rotation=rotation, mirror=mirror)
    for mirror in (False, True)
    for rotation in _ROTATIONS
)

Placement = tuple[int, int]
Candidate = tuple[float, float, tuple[tuple[str, int, bool], ...], tuple[Placement, ...]]
CostKey = tuple[int, int, str, int, int, str, bool]


def _edge_cache(
    faces: tuple[ValidatedFace, ...],
) -> dict[tuple[int, int, str], EdgeSamples]:
    cache: dict[tuple[int, int, str], EdgeSamples] = {}
    for face_index, face in enumerate(faces):
        for transform_index, transform in enumerate(_TRANSFORMS):
            transformed = apply_transform(face.image, transform)
            for edge in EDGE_ORDER:
                cache[(face_index, transform_index, edge)] = edge_samples(transformed, edge)
    return cache


def _candidate_score(
    placements: tuple[Placement, ...],
    seams: tuple[Seam, ...],
    edges: dict[tuple[int, int, str], EdgeSamples],
    costs: dict[CostKey, float],
) -> tuple[float, float]:
    scores: list[float] = []
    slot_indexes = {slot: index for index, slot in enumerate(SLOT_ORDER)}
    for seam in seams:
        left_face, left_transform = placements[slot_indexes[seam.left_slot]]
        right_face, right_transform = placements[slot_indexes[seam.right_slot]]
        scores.append(
            _edge_cost(
                left_face,
                left_transform,
                seam.left_edge,
                right_face,
                right_transform,
                seam.right_edge,
                seam.reverse_right,
                edges,
                costs,
            )
        )
    return sum(scores), max(scores)


def _edge_cost(
    left_face: int,
    left_transform: int,
    left_edge: str,
    right_face: int,
    right_transform: int,
    right_edge: str,
    reverse_right: bool,
    edges: dict[tuple[int, int, str], EdgeSamples],
    costs: dict[CostKey, float],
) -> float:
    key: CostKey = (
        left_face,
        left_transform,
        left_edge,
        right_face,
        right_transform,
        right_edge,
        reverse_right,
    )
    if key not in costs:
        costs[key] = normalized_edge_error(
            edges[(left_face, left_transform, left_edge)],
            edges[(right_face, right_transform, right_edge)],
            reverse_right,
        )
    return costs[key]


def _signature(
    placements: tuple[Placement, ...], faces: tuple[ValidatedFace, ...]
) -> tuple[tuple[str, int, bool], ...]:
    return tuple(
        (
            faces[face_index].face_id,
            _TRANSFORMS[transform_index].rotation,
            _TRANSFORMS[transform_index].mirror,
        )
        for face_index, transform_index in placements
    )


def _infer(
    manifest: ValidatedManifest,
    allow_mirror: bool,
    seams: tuple[Seam, ...],
    edges: dict[tuple[int, int, str], EdgeSamples],
    costs: dict[CostKey, float],
) -> tuple[Candidate, Candidate]:
    faces = manifest.faces
    face_indexes = sorted(range(6), key=lambda index: faces[index].face_id)
    if manifest.anchor is None:
        anchor_face = face_indexes[0]
        anchor_slot: Slot = "front"
    else:
        anchor_face = next(
            index for index, face in enumerate(faces) if face.face_id == manifest.anchor.face_id
        )
        anchor_slot = manifest.anchor.slot
    anchor_slot_index = SLOT_ORDER.index(anchor_slot)
    free_slots = tuple(index for index in range(6) if index != anchor_slot_index)
    free_faces = tuple(index for index in face_indexes if index != anchor_face)
    transform_indexes = range(8 if allow_mirror else 4)

    best: Candidate | None = None
    runner_up: Candidate | None = None
    for face_order in permutations(free_faces):
        for transforms in product(transform_indexes, repeat=5):
            mutable: list[Placement] = [(-1, -1)] * 6
            mutable[anchor_slot_index] = (anchor_face, 0)
            for slot_index, face_index, transform_index in zip(
                free_slots, face_order, transforms, strict=True
            ):
                mutable[slot_index] = (face_index, transform_index)
            placements = tuple(mutable)
            total, maximum = _candidate_score(placements, seams, edges, costs)
            candidate: Candidate = (
                total,
                maximum,
                _signature(placements, faces),
                placements,
            )
            if best is None or candidate[:3] < best[:3]:
                runner_up = best
                best = candidate
            elif runner_up is None or candidate[:3] < runner_up[:3]:
                runner_up = candidate
    if best is None or runner_up is None:
        raise RuntimeError("infer search must produce at least two candidates")
    return best, runner_up


def _locked_placements(manifest: ValidatedManifest) -> tuple[Placement, ...]:
    placements: list[Placement] = []
    for slot in SLOT_ORDER:
        face_index, face = next(
            (index, candidate)
            for index, candidate in enumerate(manifest.faces)
            if candidate.slot == slot
        )
        placements.append((face_index, _TRANSFORMS.index(face.transform)))
    return tuple(placements)


def _seam_records(
    placements: tuple[Placement, ...],
    faces: tuple[ValidatedFace, ...],
    seams: tuple[Seam, ...],
    edges: dict[tuple[int, int, str], EdgeSamples],
    costs: dict[CostKey, float],
) -> tuple[SeamScore, ...]:
    records: list[SeamScore] = []
    slot_indexes = {slot: index for index, slot in enumerate(SLOT_ORDER)}
    for seam in seams:
        left_face, left_transform = placements[slot_indexes[seam.left_slot]]
        right_face, right_transform = placements[slot_indexes[seam.right_slot]]
        left_samples = edges[(left_face, left_transform, seam.left_edge)]
        records.append(
            SeamScore(
                left_slot=seam.left_slot,
                left_edge=seam.left_edge,
                right_slot=seam.right_slot,
                right_edge=seam.right_edge,
                reverse_right=seam.reverse_right,
                score=_edge_cost(
                    left_face,
                    left_transform,
                    seam.left_edge,
                    right_face,
                    right_transform,
                    seam.right_edge,
                    seam.reverse_right,
                    edges,
                    costs,
                ),
                sample_count=left_samples.sample_count,
            )
        )
    return tuple(records)


def solve(
    manifest: ValidatedManifest,
    *,
    allow_mirror: bool,
    max_seam_score: float,
    min_confidence_gap: float,
) -> SolveResult:
    seams = canonical_seams()
    edges = _edge_cache(manifest.faces)
    costs: dict[CostKey, float] = {}
    runner_up_score: float | None = None
    confidence_gap: float | None = None
    declared_layout_score: float | None = None
    if manifest.mode == "infer":
        best, runner_up = _infer(manifest, allow_mirror, seams, edges, costs)
        total_score, maximum, _, placements = best
        runner_up_score = runner_up[0]
        confidence_gap = runner_up_score - total_score
    else:
        placements = _locked_placements(manifest)
        total_score, maximum = _candidate_score(placements, seams, edges, costs)
        declared_layout_score = total_score

    seam_records = _seam_records(placements, manifest.faces, seams, edges, costs)
    assignments = tuple(
        Assignment(
            face_id=manifest.faces[face_index].face_id,
            file=manifest.faces[face_index].file,
            slot=slot,
            transform=_TRANSFORMS[transform_index],
        )
        for slot, (face_index, transform_index) in zip(SLOT_ORDER, placements, strict=True)
    )
    findings: list[Finding] = []
    if confidence_gap is not None and confidence_gap < min_confidence_gap:
        findings.append(
            Finding(
                code="ambiguous-solution",
                message="The best and runner-up layouts are too close to distinguish safely.",
                repair="Add a trusted anchor or inspect high-scoring seams before export.",
            )
        )
    if maximum > max_seam_score:
        findings.append(
            Finding(
                code="seam-threshold-exceeded",
                message="At least one seam exceeds the selected continuity threshold.",
                repair="Inspect that seam pair; correct its source crop or face selection.",
            )
        )
    return SolveResult(
        mode=manifest.mode,
        status="pass" if not findings else "review",
        assignments=assignments,
        seams=seam_records,
        total_score=total_score,
        mean_seam_score=total_score / len(seams),
        max_seam_score=maximum,
        runner_up_score=runner_up_score,
        confidence_gap=confidence_gap,
        declared_layout_score=declared_layout_score,
        findings=tuple(findings),
        max_seam_score_threshold=max_seam_score,
        min_confidence_gap=min_confidence_gap,
        absolute_orientation_arbitrary=manifest.mode == "infer" and manifest.anchor is None,
    )
