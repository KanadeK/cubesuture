from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from cubesuture import __version__

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = f"cubesuture-examples-{__version__}"
DOCUMENTS = (
    Path("LICENSE"),
    Path("README.md"),
    Path("README.zh-CN.md"),
    Path("docs/acceptance.md"),
    Path("docs/spec.md"),
    Path("docs/troubleshooting.md"),
)


def _sources() -> tuple[Path, ...]:
    examples = tuple(
        path.relative_to(ROOT) for path in (ROOT / "examples").rglob("*") if path.is_file()
    )
    return tuple(sorted((*DOCUMENTS, *examples), key=lambda path: path.as_posix()))


def create_archive(output: Path) -> None:
    sources = _sources()
    with ZipFile(output, mode="x", compression=ZIP_STORED) as archive:
        for relative in sources:
            # A fixed timestamp and stored bytes make the archive reproducible across platforms.
            info = ZipInfo(
                filename=f"{ARCHIVE_ROOT}/{relative.as_posix()}",
                date_time=(2026, 8, 30, 0, 0, 0),
            )
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / relative).read_bytes())


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the reproducible CubeSuture example archive."
    )
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args(argv)
    create_archive(arguments.output)
    print(f"wrote {arguments.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
