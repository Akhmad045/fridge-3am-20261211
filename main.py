#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — the cake heist.

A masked pickle rappels on a spaghetti strand through the fridge's
security lasers to steal the cherry off the last slice of cake, while a
cheese wedge holds the loot sack and a ketchup bottle keeps lookout.
The wall clock says 3:00.

The image is drawn programmatically by draw.py (Pillow, build time) and
committed as entry.png; this entrypoint is stdlib-only and copies that
exact PNG to /output/entry.png so every grading run is byte-identical.
"""
import hashlib
import os
import shutil
import struct
import sys

EXPECTED_SHA256 = "8eae375e71d9892112a3a39a71d003d6c29e65ef95e4b4ecbce33e99e7c34095"

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
DST = "/output/entry.png"


def self_test():
    """Verify the gate: whole PNG, <=1024x1024, <=1 MiB, exact hash."""
    data = open(SRC, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    width, height = struct.unpack(">II", data[16:24])
    assert 0 < width <= 1024 and 0 < height <= 1024, (width, height)
    assert len(data) <= 1048576, len(data)
    digest = hashlib.sha256(data).hexdigest()
    assert digest == EXPECTED_SHA256, digest
    main()
    assert open(DST, "rb").read() == data, "copied PNG differs"
    print(f"self-test OK: {width}x{height} PNG, {len(data)} bytes, sha256 {digest[:12]}")


def main():
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    shutil.copyfile(SRC, DST)
    print("wrote", DST)


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        self_test()
    else:
        main()
