"""Run after trees742.py. Arguments are version directory and analysis directory."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from collections import Counter
import render_data742 as reader

root, folder = map(Path, sys.argv[1:])
trees = json.loads((folder/"trees742.json").read_text())
fields = {
    "Animation": {"Name","AnimationId"},
    "Bone": {"Name","CFrame","Visible"},
    "Attachment": {"Name","CFrame"},
    "Camera": {"CameraType","CameraSubject","HeadLocked","HeadScale","VRTiltAndRollEnabled"},
    "AnimationConstraint": {"Name","Enabled","IsKinematic","Attachment0","Attachment1",
                            "Transform","MaxForce","MaxTorque"},
}
reader.targets = fields
with ZipFile(folder/"unpacked.zip") as archive:
    models, _ = reader.extract(archive)
result = {}
counts = Counter()
for path, tree in trees.items():
    data = models.get("models/"+path,{})
    if any(cls=="Animation" for cls,p in tree.values()) and not data:
        xml = ET.parse(root/path)
        for i,item in enumerate(xml.iter("Item")):
            if item.get("class")=="Animation":
                props = {v.get("name"):"".join(v.itertext()).strip()
                         for v in item.findall("Properties/*")}
                data[i] = dict(Name=props["Name"],AnimationId=props["AnimationId"],
                               parent=tree[str(i)][1],**{"class":"Animation"})
    selected = {}
    for i, obj in data.items():
        cls = obj["class"]
        if cls=="Attachment":
            continue
        if tree[str(i)] != [cls,obj["parent"]]:
            raise ValueError((path,i))
        counts[cls] += 1
        selected[i] = obj
        if cls=="AnimationConstraint":
            for k in ("Attachment0","Attachment1"):
                ref = obj[k]
                selected[ref] = data[ref]
        if cls=="Camera" and obj["CameraSubject"]!=-1:
            obj["subjectClass"] = tree[str(obj["CameraSubject"])][0]
    if selected:
        result[path] = selected
print(counts)
if counts != Counter(Animation=275,Bone=37,Camera=24,AnimationConstraint=15):
    raise ValueError(counts)
Path("animation742.json").write_text(json.dumps(result,indent=1,allow_nan=False))
