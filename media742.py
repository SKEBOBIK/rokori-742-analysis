"""Verify additional resource types from the inspect742 inventory."""
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

from fontTools.ttLib import TTFont
from mutagen import File
from PIL import Image
import yaml


def mesh(data):
    line, body = data.split(b"\n", 1)
    header, stride, face_size, vertices, faces = struct.unpack_from("<HBBII", body)
    if line == b"version 4.01":
        stride, face_size = 40, 12
    elif line != b"version 2.00":
        raise ValueError("Unsupported mesh")
    offset = header + vertices * stride
    end = offset + faces * face_size
    if end > len(body) or face_size != 12:
        raise ValueError("Unexpected mesh record sizes")
    if any(max(triangle) >= vertices for triangle in struct.iter_unpack("<III", body[offset:end])):
        raise ValueError("Invalid vertex index")
    return dict(vertices=vertices, triangles=faces, trailing_bytes=len(body)-end)


def analyze(path):
    ext = path.suffix.lower()
    if ext == ".dds":
        data = path.read_bytes()
        if data[84:88] == b"DX10":
            fmt, dimension, flags, layers, _ = struct.unpack_from("<5I", data, 128)
            if fmt in (34, 61) and layers == 1 and not flags:
                height, width, _, depth, levels = struct.unpack_from("<5I", data, 12)
                if dimension not in (3, 4) or not 1 <= levels <= 32:
                    raise ValueError("Invalid DDS dimensions")
                pixel = struct.Struct("<ee" if fmt == 34 else "<B")
                sizes = []
                for level in range(levels):
                    count = max(1, width >> level) * max(1, height >> level) * max(1, depth >> level)
                    sizes.append(count * pixel.size)
                if sum(sizes) != len(data)-148:
                    raise ValueError("DDS mip sizes differ")
                pixels = sum(1 for _ in pixel.iter_unpack(memoryview(data)[148:]))
                return dict(dxgi=fmt, mip_bytes=sizes, pixels=pixels)
    if ext in (".png", ".jpg", ".dds", ".tex"):
        with Image.open(path) as image:
            image.load()
            return dict(format=image.format, size=image.size)
    if ext in (".otf", ".ttf"):
        with TTFont(path) as font:
            return dict(glyphs=font["maxp"].numGlyphs, tables=len(font.keys())-1)
    if ext in (".ogg", ".mp3"):
        audio = File(path)
        return dict(seconds=round(audio.info.length, 3), rate=audio.info.sample_rate)
    if ext == ".mesh":
        return mesh(path.read_bytes())
    if ext == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            return dict(columns=len(next(rows)), rows=sum(1 for _ in rows))
    if ext == ".js":
        subprocess.run(["node", "--check", str(path)], check=True)
        return dict(syntax="OK")
    if ext == ".yaml":
        return dict(keys=len(yaml.safe_load(path.read_bytes())))
    if ext == ".xml":
        return dict(root=ET.parse(path).getroot().tag)
    if path.name == "rbxPkgManifest.txt":
        rows = path.read_text().split()
        if rows[0] != "v0" or (len(rows)-1) % 4:
            raise ValueError("Unexpected manifest layout")
        return {rows[i]: dict(hash=rows[i+1], packed=int(rows[i+2]), size=int(rows[i+3]))
                for i in range(1, len(rows), 4)}
    if ext == ".txt":
        return dict(noncomment_lines=sum(1 for line in path.read_text(encoding="utf-8-sig").splitlines()
                                         if line.strip() and not line.startswith("#")))


if __name__ == "__main__":
    root, inventory, output = (Path(arg).resolve() for arg in sys.argv[1:])
    results = {}
    for name in json.loads(inventory.read_text(encoding="utf-8")):
        path = (root/name).resolve()
        if not path.is_relative_to(root) or path.suffix.lower() == ".webview2":
            raise ValueError("Unexpected path")
        try:
            details = analyze(path)
        except (ValueError, OSError, NotImplementedError) as error:
            details = {"error": str(error)}
        if details:
            results[name] = details
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(len(results), "inspected,", sum("error" in x for x in results.values()), "unresolved")
