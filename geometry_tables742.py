"""Reproduce the geometry header from the supplied build's read-only data."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
import sys

import pefile


def extract(path):
    with pefile.PE(str(path), fast_load=True) as image:
        data = next(s.get_data() for s in image.sections if s.Name.rstrip(b"\0") == b".rdata")
    signature = bytes([255])*16 + bytes([0, 8, 3]) + bytes([255])*13 + bytes([0, 1, 9])
    start = data.index(signature)
    cases = data[start:start+4096]
    if sha256(cases).hexdigest() != "19bf7699e214903d72c94c296546f2e31337d637a1e4b118c3108a0f428e809b":
        raise ValueError("Unexpected triangle table")
    faces = [1,0,2,3, 0,1,5,4, 0,4,6,2, 4,5,7,6, 2,6,7,3, 1,3,7,5]
    axes = [1,0,0, 0,1,0, 0,0,1, -1,0,0, 0,-1,0, 0,0,-1]
    directions = pack("<18f", *axes)
    if data.count(directions) != 2 or pack("<24I", *faces) + directions not in data:
        raise ValueError("Cube data differs")
    ends = [[i for i in range(8) if edge in cases[16*(1<<i):16*(1<<i)+3]]
            for edge in range(12)]
    if any(len(pair) != 2 for pair in ends):
        raise ValueError("Inconsistent edge endpoints")
    print("/* Generated from .rdata by geometry_tables742.py */")
    for name, rows in [
        ("cube_faces", [faces[i:i+4] for i in range(0,24,4)]),
        ("axis_vectors", [axes[i:i+3] for i in range(0,18,3)]),
        ("edge_ends", ends),
        ("triangles", [unpack_from("<16b", cases, i) for i in range(0,4096,16)]),
    ]:
        print(f"static const signed char {name}[{len(rows)}][{len(rows[0])}] = {{")
        for row in rows:
            print("    {" + ", ".join(map(str, row)) + "},")
        print("};")


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
