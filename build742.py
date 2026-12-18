"""Build the native reconstruction using the reference executable only as data."""
import hashlib
import os
import struct
from pathlib import Path
import subprocess
import sys
import tempfile

from rka2 import EXE_SHA256, entries


def resource_file(archive):
    # Win32 .res begins with a null header. RT_RCDATA = 10, resource ID = 2.
    header = struct.Struct("<IIHHHHIHHII")
    empty = header.pack(0, 32, 65535, 0, 65535, 0, 0, 0, 0, 0, 0)
    record = header.pack(len(archive), 32, 65535, 10, 65535, 2, 0, 0x30, 0, 0, 0)
    return empty + record + bytes(archive) + bytes(-len(archive) % 4)


def build(reference, compiler, output):
    image = reference.read_bytes()
    if hashlib.sha256(image).hexdigest() != EXE_SHA256:
        raise ValueError("Wrong build. Expected RokoriPlayerBeta.exe version 742.")
    archive = memoryview(image)[467024:467024 + 61966686]
    paths = [name for name, _, _ in entries(archive)]
    if len(set(paths)) != 149 or len(paths) != 149:
        raise ValueError("Unexpected resource inventory")
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().with_name("Recovered742.c")
    target = output / "RokoriPlayerBeta.exe"
    if target.exists() and (target.samefile(reference) or
                            hashlib.sha256(target.read_bytes()).hexdigest() == EXE_SHA256):
        raise ValueError("Refusing to overwrite the installed client")
    with tempfile.TemporaryDirectory(dir=output, ignore_cleanup_errors=True) as temp:
        root = Path(temp)
        (root / "assets.res").write_bytes(resource_file(archive))
        subprocess.run([compiler, "cc", "-std=c17", "-Wall", "-Wextra", "-Werror",
                        "-O2", "-municode", str(source), "assets.res", "-lbcrypt",
                        "-o", "result.exe"], cwd=root, check=True)
        subprocess.run([root / "result.exe", "--verify"], check=True)
        os.replace(root / "result.exe", target)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: python build742.py REFERENCE_EXE ZIG_EXE OUTPUT_DIRECTORY")
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
