from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from cubesuture import __version__
from cubesuture.manifest import InputError, load_manifest
from cubesuture.report import OutputError, write_outputs
from cubesuture.solver import solve

DEFAULT_MAX_SEAM_SCORE = 0.1
DEFAULT_MIN_CONFIDENCE_GAP = 0.01


def _unit_interval(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a number from 0 to 1") from error
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError("must be a number from 0 to 1")
    return number


def _confidence_gap(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a number from 0 to 12") from error
    if not 0 <= number <= 12:
        raise argparse.ArgumentTypeError("must be a number from 0 to 12")
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cubesuture",
        description="Recover and audit cubemap face order, rotation, and seam continuity.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a manifest and its six images")
    validate.add_argument("manifest", type=Path)

    solve_command = commands.add_parser("solve", help="solve or audit a cubemap")
    solve_command.add_argument("manifest", type=Path)
    solve_command.add_argument("--output", type=Path, required=True)
    solve_command.add_argument("--emit-faces", action="store_true")
    solve_command.add_argument("--allow-mirror", action="store_true")
    solve_command.add_argument(
        "--max-seam-score",
        type=_unit_interval,
        default=DEFAULT_MAX_SEAM_SCORE,
        metavar="FLOAT",
    )
    solve_command.add_argument(
        "--min-confidence-gap",
        type=_confidence_gap,
        default=DEFAULT_MIN_CONFIDENCE_GAP,
        metavar="FLOAT",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        manifest = load_manifest(arguments.manifest)
        if arguments.command == "validate":
            width, height = manifest.faces[0].image.size
            print(f"valid {manifest.mode} cubemap: 6 faces, {width}x{height} pixels")
            return 0
        result = solve(
            manifest,
            allow_mirror=arguments.allow_mirror,
            max_seam_score=arguments.max_seam_score,
            min_confidence_gap=arguments.min_confidence_gap,
        )
        write_outputs(
            arguments.output,
            manifest,
            result,
            emit_faces=arguments.emit_faces,
        )
        print(f"{result.status}: wrote report to {arguments.output}")
        return 0 if result.status == "pass" else 1
    except (InputError, OutputError) as error:
        print(f"cubesuture: error: {error}", file=sys.stderr)
        return 2
