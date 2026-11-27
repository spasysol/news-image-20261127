#!/usr/bin/env python3
"""Carry the 27 November 2026 front page to the grader's output folder.

The picture itself ships in this repository as entry.png: a front page
drawn for Friday 27 November 2026. North Korea's wider tactical nuclear
deployment leads the page; the EU summit on the budget and Ukraine aid
and the Macy's parade called off by the storm fill the lower half; a
ticker carries the tariff, Cairo and F-16 news of the day. This script
only moves those exact bytes to entry.png under the output folder. It
touches no clock, no network and no randomness, so a second run writes
the same bytes as the first.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

MAGIC = bytes((0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))
CAP = 1 << 20
SIDE = 1024


def die(msg):
    print("news-image-20261127: " + msg, file=sys.stderr)
    raise SystemExit(1)


def walk(data):
    """Walk the chunks past the signature; return their kinds and end."""
    kinds = []
    at = 8
    while at + 8 <= len(data):
        size = struct.unpack(">I", data[at:at + 4])[0]
        kind = data[at + 4:at + 8]
        end = at + 12 + size
        if end > len(data):
            die("chunk %r runs past the end of the file" % kind)
        body = data[at + 8:at + 8 + size]
        want = struct.unpack(">I", data[end - 4:end])[0]
        if zlib.crc32(kind + body) & 0xFFFFFFFF != want:
            die("chunk %r fails its checksum" % kind)
        kinds.append(kind)
        at = end
        if kind == b"IEND":
            break
    return kinds, at


def check(data):
    """Refuse anything that is not a whole 1024x1024 PNG under 1 MiB."""
    if len(data) < 33 or data[:8] != MAGIC:
        die("entry.png does not start with a PNG signature")
    if data[12:16] != b"IHDR":
        die("entry.png has no IHDR chunk")
    wide, tall = struct.unpack(">II", data[16:24])
    if (wide, tall) != (SIDE, SIDE):
        die("entry.png is %d by %d, want 1024 by 1024" % (wide, tall))
    if len(data) > CAP:
        die("entry.png is %d bytes, over the 1 MiB cap" % len(data))
    kinds, end = walk(data)
    if b"IEND" not in kinds:
        die("entry.png has no IEND chunk")
    if end != len(data):
        die("entry.png has bytes after its IEND chunk")


def outdir_from(argv):
    if "--out" in argv:
        spot = argv.index("--out")
        if spot + 1 < len(argv):
            return argv[spot + 1]
    for arg in argv:
        if arg.startswith("--out="):
            return arg[len("--out="):]
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def main(argv):
    root = Path(__file__).resolve().parent
    source = root / "entry.png"
    if not source.is_file():
        die("entry.png is missing from the repository")
    data = source.read_bytes()
    check(data)
    folder = Path(outdir_from(argv))
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "entry.png"
    target.write_bytes(data)
    # The grader collects outputs as another user, so the file must be
    # readable by everyone, whatever the process umask is.
    target.chmod(0o644)
    landed = target.read_bytes()
    if landed != data:
        die("entry.png copy does not match the repository bytes")
    print("news-image-20261127: wrote %s (%d bytes)" % (target, len(data)))


if __name__ == "__main__":
    main(sys.argv[1:])
