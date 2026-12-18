"""Cross-check property names in PE read-only data against serialized build 742 objects."""
from collections import Counter, defaultdict
from pathlib import Path
from struct import unpack_from, pack
from zipfile import ZipFile
import json
import re
import sys
import pefile

fields = set("""WalkSpeed JumpPower JumpHeight MaxSlopeAngle Gravity HipHeight
UseJumpPower CanCollide CollisionGroupId Friction Elasticity Anchored
AutoJumpEnabled AutoRotate CanTouch CanQuery""".split())


def decode(kind, data, count):
    if kind == 2 and len(data) == count:
        return [bool(value) for value in data]
    if kind not in (3, 4) or len(data) != count * 4:
        raise ValueError((kind, count, len(data)))
    result = []
    for i in range(count):
        bits = int.from_bytes(data[i::count], "big")
        if kind == 3:
            result.append((bits >> 1) ^ -(bits & 1))
        else:
            word = (bits >> 1) | ((bits & 1) << 31)
            result.append(unpack_from("<f", pack("<I", word))[0])
    return result


def inspect_models(archive):
    classes = {}
    values = defaultdict(lambda: defaultdict(Counter))
    for name in archive.namelist():
        if not name.endswith(("-PROP.bin", "-INST.bin")):
            continue
        model = name.rsplit("/", 1)[0]
        with archive.open(name) as stream:
            class_id, length = unpack_from("<II", stream.read(8))
            label = stream.read(length).decode()
            kind = stream.read(1)[0]
            if name.endswith("-INST.bin"):
                classes[model, class_id] = label, unpack_from("<I", stream.read(4))[0]
            elif label in fields:
                cls, count = classes[model, class_id]
                values[model][cls + "." + label].update(decode(kind, stream.read(), count))
    return values


def names(path):
    with pefile.PE(str(path), fast_load=True) as image:
        block = next(s.get_data() for s in image.sections if s.Name.rstrip(b"\0") == b".rdata")
    return sorted(name for name in fields if re.search(rb"\0" + name.encode() + rb"\0", block))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    report = {name: names(root / name) for name in ("RobloxPlayerBeta.exe", "RobloxPlayerBeta.dll")}
    with ZipFile(sys.argv[2]) as archive:
        report["models"] = inspect_models(archive)
    Path(sys.argv[3]).write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
