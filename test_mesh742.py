"""Run with Render742.dll, Mesh742.dll and the build root."""
from test_render742 import c, Camera, Vec, F, P, I, identity, Path, sys, json, math
import struct
import hashlib

class Mesh(c.Structure):
    _fields_ = [(k,c.c_uint32) for k in ("count","faces","stride","levels")]
    _fields_ += [("start",c.c_uint32*6),("vertices",c.c_void_p),("indices",c.c_void_p)]

lib = c.CDLL(str(Path(sys.argv[2]).resolve()))
parse = lib.mesh742
parse.argtypes = c.c_char_p,c.c_size_t,P(Mesh)
draw = lib.drawmesh742
draw.argtypes = P(Mesh),c.c_uint,P(Camera),c.c_uint32,P(c.c_uint32),P(F)
root = Path(sys.argv[3])
report = {}
for path in sorted(root.rglob("*.mesh")):
    if "RobloxPlayerBeta.exe.WebView2" in path.parts:
        continue
    raw = path.read_bytes()
    m = Mesh()
    assert parse(raw,len(raw),m), path
    for bad in (raw[:-1],raw+b"x",raw[:17]+b"\xff"*4+raw[21:],
                raw[:-4]+b"\xff"*4):
        assert not parse(bad,len(bad),Mesh())
    offset = 13+struct.unpack_from("<H",raw,13)[0]
    points = list(zip(*(struct.unpack_from("<3f",raw,offset+i*m.stride)
                        for i in range(m.count))))
    center = [(min(axis)+max(axis))/2 for axis in points]
    radius = max(max(axis)-min(axis) for axis in points)
    camera = Camera(identity,60,.0001,128,128)
    camera.view.p = Vec(*center)
    camera.view.p.z += radius*1.6
    levels = []
    for i in range(m.levels):
        pixels = (c.c_uint32*16384)()
        depth = (F*16384)(*([math.inf]*16384))
        assert draw(m,i,camera,1,pixels,depth)>=0
        assert sum(pixels)>0
        assert all(bool(x)==math.isfinite(z) for x,z in zip(pixels,depth))
        levels.append([m.start[i+1]-m.start[i],sum(pixels)])
    assert draw(m,m.levels,camera,1,pixels,depth)==-1
    report[path.relative_to(root).as_posix()] = dict(sha256=hashlib.sha256(raw).hexdigest(),
        vertices=m.count,stride=m.stride,levels=levels)
assert len(report)==45 and sum(len(r["levels"]) for r in report.values())==53
print(sum(r["vertices"] for r in report.values()),sum(t for r in report.values() for t,p in r["levels"]))
print([k for k,r in report.items() if any(not p for t,p in r["levels"])][:5])
print([r["levels"] for r in report.values() if len(r["levels"])>1])
Path("mesh742.json").write_text(json.dumps(report,indent=1))

if len(sys.argv)>4:
    import render_data742 as reader
    reader.targets = {"MeshPart":{"HasSkinnedMesh","MeshId"}}
    with reader.ZipFile(sys.argv[4]) as archive:
        models,_ = reader.extract(archive)
    parts = [o for d in models.values() for o in d.values()]
    skinned = [o for o in parts if o["HasSkinnedMesh"]]
    assert (len(parts),len(skinned))==(301,27)
    assert all(o["MeshId"].startswith(("http://","https://","rbxassetid://")) for o in skinned)
    print("Binary MeshPart records",len(parts),"external skinned references",len(skinned))
