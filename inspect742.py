"""Read-only inventory and local container extraction for the reference installation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

import lz4.block
import pefile
import zstandard
from rka2 import entries, EXE_SHA256


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def model(data, name, archive):
    classes = Counter()
    if not data.startswith(b"<roblox!"):
        root = ET.fromstring(data)
        classes.update(item.get("class") for item in root.iter("Item"))
        return dict(format="XML", classes=classes)
    position = 32
    codecs = Counter()
    while position < len(data):
        tag, packed, size, _ = struct.unpack_from("<4sIII", data, position)
        position += 16
        end = position + (packed or size)
        if end > len(data) or size > 320 * 1024**2:
            raise ValueError("Invalid chunk size")
        block = data[position:end]
        position = end
        codec = "raw"
        if packed:
            if block.startswith(bytes.fromhex("28b52ffd")):
                codec = "zstd"
                block = zstandard.ZstdDecompressor().decompress(block, max_output_size=size)
            else:
                codec = "lz4"
                block = lz4.block.decompress(block, uncompressed_size=size)
        if len(block) != size:
            raise ValueError("Wrong expanded length")
        if tag == b"INST":
            n = u32(block, 4)
            classes[block[8:8+n].decode()] += u32(block, 9+n)
        kind = tag.rstrip(b"\0").decode()
        if not kind.isalnum():
            raise ValueError("Invalid tag")
        archive.writestr(f"models/{name}/{codecs.total():05}-{kind}.bin", block)
        codecs[codec] += 1
    if tag != b"END\0" or classes.total() != u32(data, 20):
        raise ValueError("Model instance total or end marker differs")
    return dict(format="binary", chunks=codecs, classes=classes)


def shaders(data, name, archive):
    magic, ext = (b"#version", "glsl") if "glsl" in name else (
        (bytes.fromhex("03022307"), "spv") if "vulkan" in name else (b"DXBC", "dxbc"))
    starts = [match.start() for match in re.finditer(re.escape(magic), data)]
    extracted = 0
    for i, start in enumerate(starts):
        limit = starts[i+1] if i+1 < len(starts) else len(data)
        if ext == "dxbc":
            end = start + u32(data, start+24)
            if end > limit or end < start+32:
                continue
        elif ext == "glsl":
            end = data.find(b"\0", start, limit)
            if end == -1:
                end = limit
        else:
            end = start + 20
            last_return = None
            while end+4 <= limit:
                instruction = u32(data, end)
                words = instruction >> 16
                if not words or end+4*words > limit:
                    break
                end += 4*words
                if instruction == 0x10038:
                    last_return = end
            if not last_return:
                continue
            end = last_return
        archive.writestr(f"shaders/{name}/{start:08x}.{ext}", data[start:end])
        extracted += 1
    return dict(format=ext, signatures=len(starts), candidates=extracted)


def inspect(root, output):
    output.mkdir(parents=True, exist_ok=True)
    report = {}
    with ZipFile(output/"unpacked.zip", "x", ZIP_STORED) as archive:
        for folder in ("content", "ExtraContent", "PlatformContent", "shaders", "ssl",
                       "WebView2RuntimeInstaller", "."):
            paths = root.glob("*") if folder == "." else (root/folder).rglob("*")
            for path in sorted(paths):
                if not path.is_file() or not path.resolve().is_relative_to(root):
                    continue
                name = path.relative_to(root).as_posix()
                data = path.read_bytes()
                record = dict(size=len(data), sha256=sha256(data).hexdigest())
                report[name] = record
                suffix = path.suffix.lower()
                if suffix in (".rbxm", ".rbxl", ".rbxmx"):
                    record.update(model(data, name, archive))
                elif suffix == ".pack":
                    record.update(shaders(data, name, archive))
                elif suffix in (".exe", ".dll"):
                    pe = pefile.PE(data=data, fast_load=True)
                    record["sections"] = [s.Name.rstrip(b"\0").decode("ascii","replace") for s in pe.sections]
                    pe.close()
                    if record["sha256"] == EXE_SHA256:
                        for item, _, payload in entries(memoryview(data)[467024:62433710]):
                            if ".." in item or ":" in item or "\\" in item or item.startswith("/"):
                                raise ValueError("Invalid path")
                            archive.writestr("RKA2/"+item, payload)
                elif suffix in (".json", ".dict"):
                    try:
                        record["json"] = type(json.loads(data)).__name__
                    except (ValueError, UnicodeError):
                        record["json"] = "unparsed"
                elif data.startswith(b"DDS "):
                    record["height"], record["width"] = struct.unpack_from("<II", data, 12)
                elif data.startswith(b"\x89PNG"):
                    record["width"], record["height"] = struct.unpack_from(">II", data, 16)
                elif suffix == ".mesh":
                    record["version"] = data[:24].splitlines()[0].decode("ascii","replace")
                elif suffix == ".pem":
                    record["certificates"] = data.count(b"BEGIN CERTIFICATE")
    (output/"inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(len(report), "files inventoried")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
