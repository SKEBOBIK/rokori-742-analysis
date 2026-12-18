"""Rebuild only numerical PE resources as data-only Windows libraries."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys

import pefile


def resources(path):
    with pefile.PE(str(path), fast_load=True) as image:
        image.parse_data_directories(directories=[2])
        tree = {}
        for kind in image.DIRECTORY_ENTRY_RESOURCE.entries:
            for item in kind.directory.entries:
                for language in item.directory.entries:
                    key = (kind.id, item.id, language.id)
                    if None in key or key in tree:
                        raise ValueError(f"Unsupported resource {key}")
                    data = language.data.struct
                    blob = image.get_data(data.OffsetToData, data.Size)
                    if len(blob) != data.Size:
                        raise ValueError("Truncated resource")
                    tree[key] = blob
        return tree


def strings(block, data):
    position = 0
    result = {}
    for i in range(16):
        length = struct.unpack_from("<H", data, position)[0] * 2
        position += 2
        if length:
            result[(block-1)*16+i] = data[position:position+length].decode("utf-16le")
        position += length
    return result


def rebuild(original, output, zig):
    folder = output / original.name
    folder.mkdir(parents=True, exist_ok=True)
    tree = resources(original)
    header = struct.Struct("<IIHHHHIHHII")
    inventory = {}
    with (folder/"data.res").open("wb") as stream:
        stream.write(header.pack(0, 32, 65535, 0, 65535, 0, 0, 0, 0, 0, 0))
        for (kind, item, language), data in tree.items():
            name = f"{kind}-{item}-{language}"
            inventory[name] = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
            (folder/f"{name}.bin").write_bytes(data)
            if kind == 6:
                (folder/f"{name}.json").write_text(json.dumps(strings(item, data),
                    ensure_ascii=False, indent=2), encoding="utf-8")
            stream.write(header.pack(len(data), 32, 65535, kind, 65535, item,
                                     0, 0x30, language, 0, 0))
            stream.write(data)
            stream.write(bytes(-len(data) % 4))
    subprocess.run([zig, "lld-link", "/dll", "/noentry", "/machine:x64", "/nodefaultlib",
                    "/out:resources-only.dll", "data.res"], cwd=folder, check=True)
    result = folder/"resources-only.dll"
    if resources(result) != tree:
        raise ValueError("Resource bytes or identifiers differ")
    with pefile.PE(str(result), fast_load=True) as pe:
        if pe.OPTIONAL_HEADER.AddressOfEntryPoint or any(s.Characteristics & 0x20000000 for s in pe.sections):
            raise ValueError("Unexpected executable content")
    print(original.name, len(tree), "resources verified")
    return inventory


if __name__ == "__main__":
    root, output, zig = (Path(arg).resolve() for arg in sys.argv[1:])
    report = {name: rebuild(root/name, output, zig)
              for name in ("RobloxPlayerBeta.exe", "RobloxPlayerBeta.dll")}
    (output/"resources742.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
