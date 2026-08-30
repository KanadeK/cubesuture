from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
from zipfile import ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def run(command: Sequence[str | Path], *, expected: tuple[int, ...] = (0,)) -> None:
    printable = " ".join(str(part) for part in command)
    print(f"\n> {printable}", flush=True)
    completed = subprocess.run(
        [str(part) for part in command],
        cwd=ROOT,
        check=False,
    )
    if completed.returncode not in expected:
        raise RuntimeError(
            f"command exited {completed.returncode}; expected {expected}: {printable}"
        )


def one(directory: Path, pattern: str) -> Path:
    matches = sorted(directory.glob(pattern))
    if len(matches) != 1:
        raise RuntimeError(f"expected one {pattern} in {directory}, found {len(matches)}")
    return matches[0]


def verify_generated_examples(temporary: Path) -> None:
    generated = temporary / "generated-examples"
    run([sys.executable, ROOT / "scripts/generate_examples.py", generated])
    committed_root = ROOT / "examples"
    committed = sorted(
        path.relative_to(committed_root) for path in committed_root.rglob("*") if path.is_file()
    )
    regenerated = sorted(
        path.relative_to(generated) for path in generated.rglob("*") if path.is_file()
    )
    if regenerated != committed:
        raise RuntimeError("regenerated example file set differs from committed examples")
    for relative in committed:
        regenerated_path = generated / relative
        committed_path = committed_root / relative
        if relative.suffix == ".png":
            with (
                Image.open(regenerated_path) as regenerated_image,
                Image.open(committed_path) as committed_image,
            ):
                regenerated_pixels = (
                    regenerated_image.mode,
                    regenerated_image.size,
                    regenerated_image.tobytes(),
                )
                committed_pixels = (
                    committed_image.mode,
                    committed_image.size,
                    committed_image.tobytes(),
                )
            if regenerated_pixels != committed_pixels:
                raise RuntimeError(f"regenerated example pixels differ: {relative}")
        elif regenerated_path.read_text(encoding="utf-8") != committed_path.read_text(
            encoding="utf-8"
        ):
            raise RuntimeError(f"regenerated example text differs: {relative}")


def verify_wheel(wheel: Path) -> None:
    with ZipFile(wheel) as archive:
        names = archive.namelist()
    if "cubesuture/py.typed" not in names:
        raise RuntimeError("wheel does not contain cubesuture/py.typed")
    if not any(name.endswith(".dist-info/licenses/LICENSE") for name in names):
        raise RuntimeError("wheel does not contain the MIT license")


def verify_installed_cli(temporary: Path, wheel: Path) -> None:
    environment = temporary / "installed"
    run([sys.executable, "-m", "venv", environment])
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    cubesuture = environment / ("Scripts/cubesuture.exe" if os.name == "nt" else "bin/cubesuture")
    run([python, "-m", "pip", "install", "--disable-pip-version-check", wheel])
    run([cubesuture, "--version"])
    run([cubesuture, "validate", ROOT / "examples/scrambled/manifest.json"])

    passing = temporary / "installed-pass"
    run(
        [
            cubesuture,
            "solve",
            ROOT / "examples/scrambled/manifest.json",
            "--output",
            passing,
            "--emit-faces",
            "--max-seam-score",
            "0.001",
            "--min-confidence-gap",
            "0.001",
        ]
    )
    run(
        [
            cubesuture,
            "solve",
            ROOT / "examples/ambiguous/manifest.json",
            "--output",
            temporary / "installed-review",
        ],
        expected=(1,),
    )
    invalid_output = temporary / "installed-invalid"
    run(
        [
            cubesuture,
            "solve",
            ROOT / "examples/invalid/manifest.json",
            "--output",
            invalid_output,
        ],
        expected=(2,),
    )
    if invalid_output.exists():
        raise RuntimeError("invalid installed-CLI example created an output directory")

    parsed: object = json.loads((passing / "report.json").read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise RuntimeError("installed-CLI report is not a JSON object")
    report = cast(dict[str, object], parsed)
    if report.get("status") != "pass":
        raise RuntimeError("installed-CLI report did not pass")
    assignments = report.get("assignments")
    if not isinstance(assignments, list) or len(assignments) != 6:
        raise RuntimeError("installed-CLI report does not contain six assignments")
    seams = report.get("seams")
    if not isinstance(seams, list) or len(seams) != 12:
        raise RuntimeError("installed-CLI report does not contain 12 seams")
    for slot in ("front", "right", "back", "left", "up", "down"):
        with Image.open(passing / "faces" / f"{slot}.png") as image:
            image.verify()


def main() -> int:
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="check-", dir=reports) as raw_temporary:
        temporary = Path(raw_temporary)
        run(["uv", "lock", "--check"])
        run([sys.executable, "-m", "ruff", "format", "--check", "src", "tests", "scripts"])
        run([sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"])
        run([sys.executable, "-m", "mypy", "src", "scripts"])
        run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                temporary / "pytest",
                "--cov=cubesuture",
                "--cov-branch",
                "--cov-report=term-missing",
            ]
        )
        verify_generated_examples(temporary)

        requirements = temporary / "runtime-requirements.txt"
        run(
            [
                "uv",
                "export",
                "--frozen",
                "--no-dev",
                "--no-emit-project",
                "--output-file",
                requirements,
            ]
        )
        run([sys.executable, "-m", "pip_audit", "--strict", "--requirement", requirements])

        distributions = temporary / "dist"
        distributions.mkdir()
        run(
            [
                "uv",
                "build",
                "--sdist",
                "--out-dir",
                distributions,
                "--no-create-gitignore",
            ]
        )
        source_distribution = one(distributions, "cubesuture-*.tar.gz")
        run(
            [
                "uv",
                "build",
                "--wheel",
                source_distribution,
                "--out-dir",
                distributions,
                "--no-create-gitignore",
            ]
        )
        wheel = one(distributions, "cubesuture-*.whl")
        verify_wheel(wheel)

        example_archive = distributions / "cubesuture-examples-0.1.0.zip"
        run([sys.executable, ROOT / "scripts/package_release.py", example_archive])
        verify_installed_cli(temporary, wheel)

    print("\nCubeSuture release gate passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
