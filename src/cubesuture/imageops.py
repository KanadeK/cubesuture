from __future__ import annotations

from typing import cast

from PIL import Image

from cubesuture.model import Edge, EdgeSamples, Transform


def apply_transform(image: Image.Image, transform: Transform) -> Image.Image:
    transformed = (
        image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if transform.mirror else image.copy()
    )
    rotations = {
        0: None,
        90: Image.Transpose.ROTATE_270,
        180: Image.Transpose.ROTATE_180,
        270: Image.Transpose.ROTATE_90,
    }
    operation = rotations[transform.rotation]
    return transformed if operation is None else transformed.transpose(operation)


def edge_samples(image: Image.Image, edge: Edge) -> EdgeSamples:
    rgb_image = image.convert("RGB")
    width, height = rgb_image.size
    coordinates = {
        "top": ((x, 0) for x in range(width)),
        "right": ((width - 1, y) for y in range(height)),
        "bottom": ((x, height - 1) for x in range(width)),
        "left": ((0, y) for y in range(height)),
    }
    values = tuple(
        channel
        for point in coordinates[edge]
        for channel in cast(tuple[int, int, int], rgb_image.getpixel(point))
    )
    return EdgeSamples(values=values, sample_count=len(values) // 3)


def normalized_edge_error(left: EdgeSamples, right: EdgeSamples, reverse_right: bool) -> float:
    if left.sample_count != right.sample_count:
        raise ValueError("edge sample counts must match")
    right_pixels = [right.values[index : index + 3] for index in range(0, len(right.values), 3)]
    if reverse_right:
        right_pixels.reverse()
    right_rgb = tuple(channel for pixel in right_pixels for channel in pixel)
    difference = sum(abs(a - b) for a, b in zip(left.values, right_rgb, strict=True))
    return difference / (left.sample_count * 3 * 255)
