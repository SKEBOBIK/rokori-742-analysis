"""Run with Render742.dll and Deform742.dll as arguments."""
import test_render742 as r
from test_rig742 import bind, P, I, Frame, c, pose, identity, frame, apply, math
from pathlib import Path
import json

solve = bind("deformation", I, I,I,P(I),P(I),*([P(Frame)]*7),P(c.c_ubyte))
headview = bind("headview",I,P(Frame),P(Frame),I,r.F,P(Frame))
models = json.loads(Path(__file__).with_name("animation742.json").read_text())
d = next(v for k,v in models.items() if k.endswith("/R15-plus.rbxm"))
edges = []
for k,o in d.items():
    if o["class"]=="Bone":
        edges.append((o["parent"],int(k),frame(o["CFrame"]),identity,identity,o["Name"]))
    elif o["class"]=="AnimationConstraint":
        assert o["Enabled"] and o["IsKinematic"]
        a,b = [d[str(o[key])] for key in ("Attachment0","Attachment1")]
        edges.append((a["parent"],b["parent"],frame(a["CFrame"]),frame(o["Transform"]),
                      frame(b["CFrame"]),o["Name"]))
nodes = sorted({i for e in edges for i in e[:2]})
n,m = len(nodes),len(edges)
assert (n,m)==(53,52)
parents,children = [(I*m)(*(nodes.index(e[j]) for e in edges)) for j in (0,1)]
a,rest,b = [(Frame*m)(*(e[j] for e in edges)) for j in (2,3,4)]
points = [[0,0,0],[1,0,0],[0,1,0],[0,0,1]]
for target in (None,"LeftWrist","Spine","LeftHandPinky1"):
    animated = (Frame*m)(*(pose if e[5]==target else e[3] for e in edges))
    base,world,delta = [(Frame*n)(*([identity]*n)) for _ in range(3)]
    assert solve(n,m,parents,children,a,rest,animated,b,base,world,delta,(c.c_ubyte*n)())
    affected = {e[1] for e in edges if e[5]==target}
    for _ in range(n):
        affected.update(e[1] for e in edges if e[0] in affected)
    assert bool(affected)==bool(target)
    for i,node in enumerate(nodes):
        for p in points:
            assert math.dist(apply(delta[i],apply(base[i],p)),apply(world[i],p)) < .001
        moved = max(math.dist(apply(base[i],p),apply(world[i],p)) for p in points)
        assert (moved>.001)==(node in affected)
    print(target,len(affected))
tested = 0
for path,items in models.items():
    for k,obj in items.items():
        if obj["class"]!="Camera":
            continue
        base = frame(r.models["models/"+path][k]["CFrame"])
        local = frame({"rotation":2,"x":1,"y":0,"z":0})
        out = Frame()
        for lock in (0,1,obj["HeadLocked"]):
            s = obj["HeadScale"]
            assert headview(base,local,lock,s,out)
            assert math.dist(apply(out,points[0]),apply(base,[s*lock,0,0])) < .001
        assert not headview(base,local,1,float("nan"),out)
        tested += 1
assert tested==24
