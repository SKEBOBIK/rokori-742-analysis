"""Tests for the rebuilt library only. Run with 64-bit Python on Windows."""
import ctypes as c
from pathlib import Path
import random
import sys


def verify(path):
    lib = c.CDLL(str(path.resolve()))
    ptr, size = c.c_void_p, c.c_size_t

    def bind(name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes = args
        fn.restype = result
        return fn

    forward = bind("copy_forward742", None, ptr, ptr, size)
    reverse = bind("copy_reverse742", None, ptr, ptr, size)
    fill = bind("fill742", size, ptr, c.c_int, size, size)
    find = bind("find742", ptr, ptr, c.c_int, size)
    length = bind("length742", size, ptr)
    compare = bind("compare742", c.c_int, ptr, ptr, size)
    compare_string = bind("compare_string742", c.c_int, ptr, ptr, size)
    control = bind("read_mxcsr742", c.c_uint32)
    for symbol in ("NvOptimusEnablement", "AmdPowerXpressRequestHighPerformance"):
        assert c.c_uint32.in_dll(lib, symbol).value == 1
    assert control() & 0xFFFF0000 == 0
    rng = random.Random(742)
    cases = 0
    for n in [*range(66), 127, 128, 129, 255, 256, 511]:
        for offset in range(16):
            a = rng.randbytes(n)
            if n and offset % 3 == 0:
                a = b"\0" + a[1:]
            b = bytearray(a)
            if n and offset % 4:
                b[rng.randrange(n)] ^= 128
            left = c.create_string_buffer(bytes(offset) + a)
            right = c.create_string_buffer(bytes(b))
            p = c.addressof(left) + offset
            assert length(p) == len(a.split(b"\0")[0])
            assert compare(p, right, n) == (a > b) - (a < b)
            x, y = a.split(b"\0")[0], bytes(b).split(b"\0")[0]
            assert compare_string(p, right, n) == (x > y) - (x < y)
            for value in (0, 255, 257, -1, a[-1] if n else 1):
                position = a.find(bytes([value & 255]))
                assert find(p, value, n) == (None if position < 0 else p + position)
            buf = c.create_string_buffer(n + 5)
            start = c.addressof(buf)
            assert fill(start, -2, n + 5, 0x123456789) == 0x123456789
            assert buf.raw == b"\xfe" * (n + 5)
            forward(start, p, n)
            reverse(start + 3, start, n)
            assert buf.raw[3:3+n] == a
            forward(start, start + 3, n)
            assert buf.raw[:n] == a and buf.raw[-2:] == b"\xfe\xfe"
            cases += 1
    print(cases, "length/alignment cases passed")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable Python assertions")
    verify(Path(sys.argv[1]))
