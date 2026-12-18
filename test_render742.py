import ctypes as c
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys

if not __debug__:
    sys.exit("Enable assertions")
lib = c.CDLL(str(Path(sys.argv[1]).resolve()))
models = json.loads(Path(__file__).with_name("render742.json").read_text())["models"]
F, I, P = c.c_float, c.c_int, c.POINTER


class Vec(c.Structure):
    _fields_ = [(name, F) for name in "xyz"]


class Frame(c.Structure):
    _fields_ = [("r", F*9), ("p", Vec)]


class Camera(c.Structure):
    _fields_ = [("view", Frame), ("fov", F), ("near", F), ("width", I), ("height", I)]


class Light(c.Structure):
    _fields_ = [(name, Vec) for name in ("ambient", "sky", "front", "back", "direction")]


class Key(c.Structure):
    _fields_ = [("time", F), ("value", F)]


def bind(name, result, *args):
    fn = getattr(lib, name+"742")
    fn.restype = result
    fn.argtypes = args
    return fn


rotation = bind("rotation", I, I, P(Frame))
blend = bind("blend", I, P(F), P(F), F, P(Frame))
joint = bind("joint", I, *([P(Frame)]*5))
sample = bind("sample", I, P(Key), I, F, I, P(F))
project = bind("project", I, P(Camera), Vec, P(Vec))
triangle = bind("triangle", I, P(Camera), P(Vec), c.c_uint32, P(c.c_uint32), P(F))
shade = bind("shade", Vec, P(Light), Vec, P(c.c_uint8))
fade = bind("fade", Vec, Vec, F, F, Vec)


def frame(data):
    result = Frame()
    result.p = Vec(data["x"], data["y"], data["z"])
    if isinstance(data["rotation"], int):
        assert rotation(data["rotation"], result)
    else:
        result.r[:] = data["rotation"]
    return result


def apply(f, p):
    return [getattr(f.p, axis)+sum(f.r[3*i+j]*p[j] for j in range(3))
            for i, axis in enumerate("xyz")]


identity = Frame()
assert rotation(2, identity)
assert sum(rotation(i, Frame()) for i in range(1,37)) == 24
pose = Frame()
assert blend((F*4)(0,0,0,1), (F*4)(0,0,1,0), .5, pose)
assert math.dist(apply(pose,[1,0,0]), [0,1,0]) < 1e-5
assert blend((F*4)(0,0,0,1), (F*4)(0,0,0,-1), .5, Frame())
counts = Counter()
for objects in models.values():
    tracks = defaultdict(list)
    for data in objects.values():
        cls = data["class"]
        counts[cls] += 1
        if cls == "Camera":
            view = frame(data["CFrame"])
            camera = Camera(view,data["FieldOfView"],.1,640,360)
            center = Vec()
            assert project(camera, Vec(*apply(view,[0,0,-10])), center)
            assert math.dist((center.x,center.y),(320,180)) < .1
        if cls == "Motor6D":
            a, b, result = frame(data["C0"]), frame(data["C1"]), Frame()
            assert joint(identity, a, pose, b, result)
            for point in ([0,0,0], [1,2,-3]):
                assert math.dist(apply(result,apply(b,point)),apply(a,apply(pose,point))) < .001
        if cls == "NumberPose":
            parent = objects[str(data["parent"])]
            while parent["class"] == "Pose":
                parent = objects[str(parent["parent"])]
            assert parent["class"] == "Keyframe"
            sequence = objects[str(parent["parent"])]
            assert sequence["Name"] == "EyesOpenClose" and sequence["Loop"]
            tracks[data["Name"]].append((parent["Time"], data["Value"]))
    for track in tracks.values():
        track.sort()
        keys = (Key*len(track))(*(Key(*pair) for pair in track))
        value = F()
        for time, expected in track:
            assert sample(keys,len(keys),time,0,value) and abs(value.value-expected) < 1e-5
        for (t0,a),(t1,b) in zip(track,track[1:]):
            assert sample(keys,len(keys),(t0+t1)/2+track[-1][0],1,value)
            assert abs(value.value-(a+b)/2) < 1e-5
assert (counts["Camera"],counts["Motor6D"],counts["NumberPose"]) == (24,153,40)
print(counts)

camera = Camera(identity,90,.1,128,128)
screen = Vec()
assert not project(camera, Vec(0,0,1), screen)
assert project(camera, Vec(1,1,-2), screen) and math.dist((screen.x,screen.y),(96,32)) < .001
pixels = (c.c_uint32*16384)()
depth = (F*16384)(*([math.inf]*16384))


def draw(z, color):
    v = (Vec*3)(Vec(-1,-1,z),Vec(1,-1,z),Vec(0,1,z))
    return triangle(camera,v,color,pixels,depth)


assert draw(-2,1) == 2048
assert draw(-4,2) == 0 and pixels[64*128+64] == 1
assert draw(-1,3) > 0 and pixels[64*128+64] == 3
assert draw(1,4) == 0
cut = (Vec*3)(Vec(-.5,0,-1),Vec(.5,0,-1),Vec(0,.1,.2))
assert triangle(camera,cut,5,pixels,depth) > 0
light = Light(Vec(),Vec(),Vec(1,1,1),Vec(.5,.5,.5),Vec(0,0,-1))
rgb = (c.c_uint8*3)(255,128,0)
lit = shade(light,Vec(0,0,1),rgb)
assert lit.x == 1 and abs(lit.y-(128/255)**2) < 1e-6 and lit.z == 0
assert shade(light,Vec(0,0,-1),rgb).x == .5
assert fade(lit,.5,2,Vec(-1,0,0)).x == .25
print("Camera, joint, interpolation, clipping, depth and shader checks passed")
