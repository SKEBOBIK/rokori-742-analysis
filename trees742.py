"""Index model trees locally. Publish only aggregate class and property counts."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from render_data742 import ids, u32

root, folder = map(Path, sys.argv[1:])
inventory = json.loads((folder/"inventory.json").read_text())
trees = {}
schema = Counter()
classes = Counter()
summary = {}

def record(path, nodes, parents):
    if nodes.keys() != parents.keys():
        raise ValueError(path)
    depths = {-1: -1}
    for node in nodes:
        chain = set()
        current = node
        while current not in depths:
            if current in chain:
                raise ValueError(path)
            chain.add(current)
            current = parents[current]
        depths[node] = depths[current]+len(chain)
    counts = Counter(nodes.values())
    if "classes" in inventory[path] and counts != inventory[path]["classes"]:
        raise ValueError(path)
    classes.update(counts)
    trees[path] = {k:[v,parents[k]] for k,v in nodes.items()}
    summary[path] = [len(nodes),list(parents.values()).count(-1),max(depths.values())]

with ZipFile(folder/"unpacked.zip") as z:
    groups = defaultdict(list)
    for name in z.namelist():
        if name.startswith("models/"):
            groups[name[7:].rsplit("/",1)[0]].append(name)
    for path, entries in groups.items():
        nodes, types = {}, {}
        parents = {}
        for name in entries:
            if name.endswith("-PRNT.bin"):
                data = z.read(name)
                n = u32(data,1)
                if len(data)!=5+8*n or data[0]!=0:
                    raise ValueError(name)
                parents = dict(zip(ids(data[5:],n),ids(data[5+4*n:],n)))
                if len(parents)!=n:
                    raise ValueError(name)
            elif name.endswith(("-INST.bin","-PROP.bin")):
                with z.open(name) as f:
                    header = f.read(8)
                    key = u32(header,0)
                    label = f.read(u32(header,4)).decode()
                    kind = f.read(1)[0]
                    if name.endswith("-INST.bin"):
                        n = u32(f.read(4),0)
                        types[key] = label,n
                        for i in ids(f.read(4*n),n):
                            if i in nodes or i<0:
                                raise ValueError(name)
                            nodes[i] = label
                    else:
                        cls,n = types[key]
                        schema[cls,label,str(kind)] += n
        record(path,nodes,parents)

for path, info in inventory.items():
    if info.get("format") != "XML":
        continue
    nodes, parents = {}, {}
    def visit(element, parent):
        for item in element.findall("Item"):
            i = len(nodes)
            nodes[i] = item.attrib["class"]
            parents[i] = parent
            for prop in item.findall("Properties/*"):
                schema[nodes[i],prop.get("name"),prop.tag] += 1
            visit(item,i)
    visit(ET.parse(root/path).getroot(),-1)
    record(path,nodes,parents)

if len(trees)!=58:
    raise ValueError(len(trees))
(folder/"trees742.json").write_text(json.dumps(trees))
report = dict(models=summary, classes=classes, properties=[[*k,v] for k,v in sorted(schema.items())])
Path("schema742.json").write_text(json.dumps(report,indent=1,sort_keys=True))
print(len(trees),classes.total(),len(classes),len(schema),schema.total())

