from __future__ import annotations

from PIL import Image

from cubesuture.imageops import apply_transform, edge_samples, normalized_edge_error
from cubesuture.model import EdgeSamples, Transform


def numbered_image() -> Image.Image:
    image = Image.new("RGB", (2, 2))
    image.putdata([(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)])
    return image


def red_values(image: Image.Image) -> list[int]:
    return list(image.getchannel("R").get_flattened_data())


def test_rotation_is_clockwise() -> None:
    transformed = apply_transform(numbered_image(), Transform(rotation=90, mirror=False))

    assert red_values(transformed) == [3, 1, 4, 2]


def test_mirror_happens_before_rotation() -> None:
    transformed = apply_transform(numbered_image(), Transform(rotation=90, mirror=True))

    assert red_values(transformed) == [4, 2, 3, 1]


def test_edge_samples_follow_image_reading_direction() -> None:
    image = numbered_image()

    assert edge_samples(image, "top").values[::3] == (1, 2)
    assert edge_samples(image, "right").values[::3] == (2, 4)
    assert edge_samples(image, "bottom").values[::3] == (3, 4)
    assert edge_samples(image, "left").values[::3] == (1, 3)


def test_normalized_edge_error_can_reverse_the_right_edge() -> None:
    left = EdgeSamples(values=(0, 0, 0, 255, 255, 255), sample_count=2)
    reversed_match = EdgeSamples(values=(255, 255, 255, 0, 0, 0), sample_count=2)
    opposite = EdgeSamples(values=(255, 255, 255, 255, 255, 255), sample_count=2)

    assert normalized_edge_error(left, reversed_match, reverse_right=True) == 0.0
    assert normalized_edge_error(left, opposite, reverse_right=False) == 0.5
