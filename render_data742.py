"""Extract camera, joint and facial animation fixtures from the 742 chunk archive."""
from collections import Counter
from itertools import accumulate
import hashlib
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile
import pefile
from physics_data742 import decode

targets = {
    "Camera": {"FieldOfView", "CFrame", "Focus", "FieldOfViewMode"},
    "Motor6D": {"Name", "C0", "C1", "Enabled", "Part0", "Part1"},
    "Keyframe": {"Time"}, "KeyframeSequence": {"Name", "Loop"},
    "NumberPose": {"Name", "Value", "Weight", "EasingStyle", "EasingDirection"},
    "Pose": {"Name", "CFrame", "Weight"},
}


def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def ids(data, n):
    return list(accumulate(decode(3, data[:4*n], n)))


def frames(data, n):
    pos = 0
    result = []
    for _ in range(n):
        rotation = data[pos]
        pos += 1
        if rotation == 0:
            rotation = struct.unpack_from("<9f", data, pos)
            pos += 36
        result.append({"rotation": rotation})
    for axis in "xyz":
        for item, value in zip(result, decode(4, data[pos:pos+4*n], n)):
            item[axis] = value
        pos += 4*n
    if pos != len(data):
        raise ValueError("Unexpected CFrame length")
    return result


def values(kind, data, n):
    if kind == 16:
        return frames(data, n)
    if kind == 19:
        return ids(data, n)
    if kind == 18:
        return [int.from_bytes(data[i::n], "big") for i in range(n)]
    if kind == 5:
        return struct.unpack(f"<{n}d", data)
    if kind == 1:
        result = []
        pos = 0
        for _ in range(n):
            length = u32(data, pos)
            pos += 4
            result.append(data[pos:pos+length].decode())
            pos += length
        return result
    return decode(kind, data, n)


def extract(archive):
    models, classes, shaders = {}, {}, {}
    for entry in archive.namelist():
        if entry.endswith(".glsl"):
            source = archive.read(entry)
            if entry.endswith(("00032783.glsl", "00032db8.glsl")):
                shaders[entry] = hashlib.sha256(source).hexdigest()
            continue
        if not entry.endswith(("-PROP.bin", "-INST.bin", "-PRNT.bin")):
            continue
        model = entry.rsplit("/", 1)[0]
        if entry.endswith("-PRNT.bin"):
            if model in models:
                data = archive.read(entry)
                n = u32(data, 1)
                parents = dict(zip(ids(data[5:], n), ids(data[5+4*n:], n)))
                for key, item in models[model].items():
                    parent = parents.get(key)
                    if item["class"] == "NumberPose":
                        # The facial channels are grouped under a Folder below Head.
                        item["group"] = parent
                        parent = parents[parent]
                    item["parent"] = parent
            continue
        with archive.open(entry) as stream:
            cid, length = struct.unpack("<II", stream.read(8))
            label = stream.read(length).decode()
            kind = stream.read(1)[0]
            if entry.endswith("-INST.bin"):
                if label in targets:
                    n = u32(stream.read(4), 0)
                    refs = ids(stream.read(n*4), n)
                    classes[model, cid] = label, refs
                    for ref in refs:
                        models.setdefault(model, {})[ref] = {"class": label}
            elif (model, cid) in classes:
                cls, refs = classes[model, cid]
                if label in targets[cls]:
                    for ref, value in zip(refs, values(kind, stream.read(), len(refs))):
                        models[model][ref][label] = value
    return models, shaders


if __name__ == "__main__":
    root = Path(sys.argv[1])
    fields = set(targets) | set.union(*targets.values()) | {
        "ViewProjection", "AnimationTrack", "CameraSubject", "Animator", "WorldToViewportPoint"}
    report = {}
    for file in ("RobloxPlayerBeta.exe", "RobloxPlayerBeta.dll"):
        with pefile.PE(str(root/file), fast_load=True) as image:
            data = next(s.get_data() for s in image.sections if s.Name.rstrip(b"\0") == b".rdata")
        report[file] = sorted(field for field in fields if b"\0"+field.encode()+b"\0" in data)
    with ZipFile(sys.argv[2]) as archive:
        report["models"], report["shaders"] = extract(archive)
    print(Counter(item["class"] for model in report["models"].values() for item in model.values()))
    Path(sys.argv[3]).write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
