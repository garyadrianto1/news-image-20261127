#!/usr/bin/env python3
"""NI27 entry program: copy the pre-rendered front page to the output directory.

The image is drawn offline by the build tool; this program only copies it and
checks the copy is a whole, valid PNG of the required size.
Standard library only; no network, no reads outside this repository.
"""

import os
import struct
import sys
import zlib


def fail(message):
    print(f"main.py: {message}", file=sys.stderr)
    sys.exit(1)


def check_png(data):
    """Validate the PNG: signature, chunk checksums, IHDR size, whole file."""
    if len(data) < 8 or data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("entry.png is not a PNG file")
    pos = 8
    width = height = colour_type = None
    seen_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            fail(f"truncated PNG chunk {ctype!r}")
        chunk = data[pos + 4:end - 4]
        stored_crc = struct.unpack(">I", data[end - 4:end])[0]
        if zlib.crc32(chunk) & 0xFFFFFFFF != stored_crc:
            fail(f"PNG chunk {ctype!r} has a bad checksum")
        if ctype == b"IHDR":
            if length != 13:
                fail("PNG IHDR has the wrong length")
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
            colour_type = data[pos + 17]
        if ctype == b"IEND":
            seen_iend = True
            if end != len(data):
                fail("trailing bytes after PNG IEND chunk")
            break
        pos = end
    if width is None or height is None:
        fail("PNG has no IHDR chunk")
    if not seen_iend:
        fail("PNG has no IEND chunk")
    return width, height, colour_type


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or ""
    if not out_dir:
        fallback = os.path.join(here, "output")
        out_dir = fallback if os.path.isdir(fallback) else os.getcwd()
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        fail(f"cannot read entry.png: {exc}")
    if len(data) > 1048576:
        fail(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    width, height, colour_type = check_png(data)
    if (width, height) != (1024, 1024):
        fail(f"entry.png is {width}x{height}, expected 1024x1024")
    if colour_type != 2:
        fail(f"entry.png colour type is {colour_type}, expected 2 (truecolour RGB)")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    try:
        with open(target, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        fail(f"cannot write {target}: {exc}")
    with open(target, "rb") as handle:
        written = handle.read()
    if written != data:
        fail("written entry.png differs from the source bytes")
    print(f"wrote {target} ({len(data)} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
