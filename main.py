#!/usr/bin/env python3
"""TinyRobotCoffeeBuddy -- entry program for the make.fun
"Tiny Robot Coffee Buddy Art Jam" competition.

The entry is one square PNG picture of the cutest tiny robot buddy
holding a cup of coffee. This program writes that picture to
/output/entry.png, the path the competition gate checks:

  * square, at most 1024 x 1024 pixels
  * a whole PNG, at most 1 MiB (1,048,576 bytes)

The source artwork (artwork.png, shipped beside this file) is already
the finished entry picture: a cozy indie-game style illustration of a
tiny cream-and-teal robot with big glossy eyes, blushing cheeks and a
joyful smile, a glowing heart on its antenna, hugging a big orange
coffee mug with latte heart art and gentle steam curls, on a warm
cream background with floating coffee beans and sparkles. It was
prepared ahead of time at 1024 x 1024 (high-quality Lanczos downscale
from the 1600 x 1600 master plus a mild unsharp mask) and saved as an
optimized PNG, so this program only has to copy its bytes.

This program uses only the Python standard library, so it runs in the
grader's pinned image with no third-party packages installed and no
network access. It copies artwork.png to the output path, then verifies
the result against the gate by parsing the PNG header with struct
(square, size limits) and prints a short report.

Usage:
    python3 main.py

The output directory defaults to /output (the path the grader mounts).
Set OUTPUT_DIR to override it, e.g. OUTPUT_DIR=./output python3 main.py.
"""

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

# Competition limits from the kit's RULES.txt.
MAX_SIDE = 1024
MAX_BYTES = 1_048_576

# The bundled, already finished entry artwork, kept next to this
# entrypoint so the program works offline, from any working directory.
ARTWORK = Path(__file__).resolve().with_name("artwork.png")

# Default output location: the path the competition gate reads.
DEFAULT_OUTPUT_DIR = Path("/output")
OUTPUT_NAME = "entry.png"

# PNG file signature and the IHDR chunk that carries the dimensions.
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IHDR_LENGTH = 13


def resolve_output_path() -> Path:
    """Pick the output directory: OUTPUT_DIR, else /output, else ./output.

    The grader mounts /output, so that is tried first. When it is not
    available (a local run), fall back to ./output next to this file so
    the program can still be verified end to end. Only files inside the
    chosen directory are ever written; the directory itself is never
    removed, renamed, or chmodded.
    """
    override = os.environ.get("OUTPUT_DIR")
    if override:
        return Path(override) / OUTPUT_NAME
    try:
        DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        probe = DEFAULT_OUTPUT_DIR / ".write-test"
        probe.touch()
        probe.unlink()
        return DEFAULT_OUTPUT_DIR / OUTPUT_NAME
    except OSError:
        return Path(__file__).resolve().parent / "output" / OUTPUT_NAME


def copy_entry(source: Path, destination: Path) -> int:
    """Copy the finished artwork bytes to the output path."""
    if not source.is_file():
        raise SystemExit(f"Missing source artwork: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    return destination.stat().st_size


def read_png_dimensions(path: Path) -> tuple[str, int, int]:
    """Parse the PNG signature and IHDR chunk with the stdlib only.

    Returns (format, width, height). Raises ValueError on bad data.
    """
    with path.open("rb") as handle:
        header = handle.read(8 + 4 + 4 + IHDR_LENGTH + 4)
    if len(header) < 8 + 4 + 4 + IHDR_LENGTH + 4:
        raise ValueError("file too short to be a PNG")
    if header[:8] != PNG_SIGNATURE:
        raise ValueError("missing PNG signature")
    length, chunk_type = struct.unpack(">I4s", header[8:16])
    if chunk_type != b"IHDR" or length != IHDR_LENGTH:
        raise ValueError("first chunk is not a 13-byte IHDR")
    width, height = struct.unpack(">II", header[16:24])
    return "PNG", width, height


def verify(path: Path) -> dict:
    """Check the written file against the competition gate."""
    image_format, width, height = read_png_dimensions(path)
    size = path.stat().st_size
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    checks = {
        "format": image_format,
        "width": width,
        "height": height,
        "bytes": size,
        "sha256": digest,
        "square": width == height,
        "within_1024": width <= MAX_SIDE and height <= MAX_SIDE,
        "within_1mib": size <= MAX_BYTES,
        "is_png": image_format == "PNG",
    }
    checks["valid"] = all(
        (
            checks["square"],
            checks["within_1024"],
            checks["within_1mib"],
            checks["is_png"],
        )
    )
    return checks


def main() -> int:
    output_path = resolve_output_path()
    copy_entry(ARTWORK, output_path)
    report = verify(output_path)
    print(f"Entry written: {output_path}")
    print(f"  format: {report['format']}")
    print(f"  dimensions: {report['width']}x{report['height']}")
    print(f"  size: {report['bytes']} bytes ({report['bytes'] / 1024:.1f} KiB)")
    print(f"  sha256: {report['sha256']}")
    print(f"  square: {report['square']}")
    print(f"  within 1024x1024: {report['within_1024']}")
    print(f"  within 1 MiB: {report['within_1mib']}")
    print(f"  gate valid: {report['valid']}")
    if not report["valid"]:
        print("ERROR: entry fails the competition gate.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
