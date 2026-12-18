"""Verify the standalone reconstruction against fixture values and analytic cases."""
import ctypes as c
import json
import math
from pathlib import Path
import sys

if not __debug__:
    sys.exit("Run without -O")

number = c.c_double
vector = number * 3


class Box(c.Structure):
    _fields_ = [("low", vector), ("high", vector), ("friction", number),
                ("elasticity", number), ("collide", c.c_int)]


class Body(c.Structure):
    _fields_ = [("p", vector), ("half", vector), ("v", vector), ("ground", c.c_int)]


class Actor(c.Structure):
    _fields_ = [("body", Body), ("state", c.c_int), ("held", c.c_int)]


class Settings(c.Structure):
    _fields_ = [(key, number) for key in ("g", "speed", "power", "height", "slope")]
    _fields_ += [("power_mode", c.c_int)]


lib = c.CDLL(str(Path(sys.argv[1]).resolve()))
lib.defaults742.restype = Settings
lib.walkable742.argtypes = [c.POINTER(Settings), vector]
lib.physics742.argtypes = [c.POINTER(Body), c.POINTER(Box), c.c_size_t, number, number]
lib.move742.argtypes = [c.POINTER(Actor), c.POINTER(Box), c.c_size_t, c.POINTER(Settings),
                       number, number, c.c_int, number]
settings = lib.defaults742()
models = json.loads(Path(__file__).with_name("physics742.json").read_text())["models"]
gravity = []
avatars = 0
for props in models.values():
    for key, count in props.get("Workspace.Gravity", {}).items():
        gravity.extend([float(key)] * count)
    if "Humanoid.WalkSpeed" in props:
        avatars += sum(props["Humanoid.WalkSpeed"].values())
        for field, attr in [("WalkSpeed", "speed"), ("JumpPower", "power"),
                            ("MaxSlopeAngle", "slope"), ("JumpHeight", "height")]:
            assert list(map(float, props["Humanoid." + field])) == [c.c_float(getattr(settings, attr)).value]
        assert list(props["Humanoid.UseJumpPower"]) == ["true"]
assert avatars == 13 and sorted(gravity) == [0] + [c.c_float(settings.g).value]*8

floor = Box(vector(-100,-1,-100), vector(100,0,100), 0,0,1)
wall = Box(vector(3,0,-10), vector(3.01,20,10), 0,0,1)
roof = Box(vector(-10,4,-10), vector(10,5,10), 0,0,1)


def player():
    return Actor(Body(vector(0,1,0), vector(.5,1,.5), vector(), 1))


def step(actor, boxes, x=0, z=0, jump=False, dt=1/240):
    assert lib.move742(actor, (Box*len(boxes))(*boxes), len(boxes), settings, x,z,jump,dt)


actor = player()
step(actor, [floor], 1,1, dt=1)
assert math.isclose(math.hypot(actor.body.p[0],actor.body.p[2]), 16) and actor.state == 1
actor = player()
step(actor, [floor,wall], 1,1, dt=.5)
assert actor.body.p[0] == 2.5 and actor.body.p[2] > 5
actor = player()
step(actor, [floor,roof], jump=True, dt=.05)
assert actor.body.p[1] <= 3 and actor.body.v[1] <= 0
for mode in (1,0):
    settings.power_mode = mode
    actor = player()
    heights, states = [], []
    for _ in range(240):
        step(actor, [floor], jump=True)
        states.append(actor.state)
        heights.append(actor.body.p[1]-1)
    expected = settings.power**2/(2*settings.g) if mode else settings.height
    assert abs(max(heights)-expected) < .001
    assert states[0] == 2 and 3 in states and states.count(4) == 1 and states[-1] == 0
    print("Jump mode", mode, "peak", round(max(heights),4))

for speed in (16,1000,100000):
    body = player().body
    body.v[0] = speed
    assert lib.physics742(body, wall, 1, 0, .25)
    assert body.p[0] == 2.5 and body.v[0] == 0
wall.collide = 0
body = player().body
body.v[0] = 100
assert lib.physics742(body, wall, 1, 0, .25) and math.isclose(body.p[0],25)
body = player().body
body.v[:] = [10,-10,0]
floor.friction, floor.elasticity = .3,.5
assert lib.physics742(body, floor, 1, 0, .01)
assert math.isclose(body.v[0],5.5) and body.v[1] == 5
body = player().body
body.p[1] = 20
assert lib.physics742(body, None, 0, settings.g, .25)
assert math.isclose(body.v[1],-settings.g*.25)
assert math.isclose(body.p[1],20-.5*settings.g*.25**2)
assert lib.walkable742(settings,vector(1,1,0)) and not lib.walkable742(settings,vector(1,0,0))
body.p[1] = 0
before = bytes(body)
assert not lib.physics742(body, floor, 1, 0, .1) and bytes(body) == before
assert not lib.physics742(body, None, 0, math.nan, .1) and bytes(body) == before
print("Movement, collision, gravity, material and input checks passed")
