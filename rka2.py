"""Independent reconstruction of the RKA2 reader for RokoriPlayerBeta.exe 742."""
import hashlib
import struct
import sys
from pathlib import Path

EXE_SHA256 = "fcebc798a5e1fee2295d2c752e3440e4ea1b2a2d2c812ada42fd43a1f2222031"


def entries(data):
    magic, count = struct.unpack_from("<4sI", data)
    if magic != b"RKA2":
        raise ValueError("Invalid resource signature")
    offset = 8
    for index in range(count):
        length, = struct.unpack_from("<H", data, offset)
        offset += 2
        name = bytes(data[offset:offset + length]).decode("utf-8")
        offset += length + 128
        flags = data[offset]
        offset += 1
        offset += flags * 64
        size, = struct.unpack_from("<I", data, offset)
        offset += 4
        if offset + size > len(data):
            raise ValueError((index, name, flags, size, offset))
        yield name, flags, data[offset:offset + size]
        offset += size
    if offset != len(data):
        raise ValueError("Unexpected trailing bytes")


if __name__ == "__main__":
    image = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(image).hexdigest() != EXE_SHA256:
        raise ValueError("Expected the specific 742 build")
    resource = memoryview(image)[467024:467024 + 61966686]
    for path, kind, payload in entries(resource):
        print(path, kind, len(payload), hashlib.sha256(payload).hexdigest(), sep="\t")
