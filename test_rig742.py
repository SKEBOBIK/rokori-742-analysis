"""Run with the combined Render742 + Rig742 library."""
from test_render742 import (bind, I, P, Frame, c, models, frame, identity,
                            pose, apply, math)

import test_render742, sys, pathlib
if len(sys.argv)>2:
    test_render742.lib = c.CDLL(str(pathlib.Path(sys.argv[2]).resolve()))
rig = bind("rig", I, I, I, P(I), P(I), *([P(Frame)]*4), P(c.c_ubyte))
total = roots = files = 0
for objects in models.values():
    links = [o for o in objects.values() if o["class"] == "Motor6D" and o["Enabled"]]
    if not links:
        continue
    slots = sorted({o[k] for o in links for k in ("Part0", "Part1")})
    n, m = len(slots), len(links)
    files += 1
    total += m
    roots += n-m
    for order in (links, links[::-1]):
        a, b = [(I*m)(*(slots.index(o[k]) for o in order)) for k in ("Part0","Part1")]
        x, y = [(Frame*m)(*(frame(o[k]) for o in order)) for k in ("C0","C1")]
        poses = (Frame*m)(*(pose if o["Name"] == "LeftWrist" else identity for o in order))
        world = (Frame*n)(*([identity]*n))
        args = n,m,a,b,x,poses,y,world,(c.c_ubyte*n)()
        assert rig(*args)
        for i in range(m):
            for point in ([0,0,0], [1,2,-3], [0,1,0]):
                left = apply(world[b[i]],apply(y[i],point))
                right = apply(world[a[i]],apply(x[i],apply(poses[i],point)))
                assert math.dist(left,right) < .001
        a[0] = b[0]
        assert not rig(*args)
        a[0] = n
        assert not rig(*args)
        a[0] = 0
        b[0] = b[1]
        assert not rig(*args)
print(files, roots, total)
assert (files, roots, total) == (10,12,153)

