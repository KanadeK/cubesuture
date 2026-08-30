from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.package_release import create_archive


def test_example_archive_is_deterministic_complete_and_create_only(tmp_path: Path) -> None:
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"

    create_archive(first)
    create_archive(second)

    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as archive:
        names = archive.namelist()
        assert names == sorted(names)
        assert "cubesuture-examples-0.1.0/README.md" in names
        assert "cubesuture-examples-0.1.0/examples/scrambled/manifest.json" in names
        assert "cubesuture-examples-0.1.0/examples/ambiguous/manifest.json" in names
        assert "cubesuture-examples-0.1.0/examples/invalid/manifest.json" in names
        assert all("\\" not in name for name in names)

    with pytest.raises(FileExistsError):
        create_archive(first)
