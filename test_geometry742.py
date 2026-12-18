import ctypes as c
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import sys

if not __debug__:
    sys.exit("Enable assertions")
lib = c.CDLL(str(Path(sys.argv[1]).resolve()))
pointer = c.POINTER(c.c_float)
lib.polygonize742.argtypes = [pointer, c.c_float, pointer]
lib.direction742.argtypes = [c.c_uint, pointer]
lib.box_face742.argtypes = [c.c_uint, pointer, pointer]
corners = [(0,0,0), (1,0,0), (1,1,0), (0,1,0),
           (0,0,1), (1,0,1), (1,1,1), (0,1,1)]


def mesh(values):
    out = (c.c_float * 45)()
    n = lib.polygonize742((c.c_float * 8)(*values), 0, out)
    assert 0 <= n <= 5
    return [tuple(out[i:i+3]) for i in range(0, 9*n, 3)]


counts = Counter()
for mask in range(256):
    values = [-1 if mask & (1 << i) else 1 for i in range(8)]
    points = mesh(values)
    counts[len(points)//3] += 1
    expected = set()
    for i, j in combinations(range(8), 2):
        pair = list(zip(corners[i], corners[j]))
        if sum(a != b for a, b in pair) == 1 and values[i] != values[j]:
            expected.add(tuple((a+b)/2 for a, b in pair))
    assert set(points) == expected
    assert all(len(set(points[i:i+3])) == 3 for i in range(0, len(points), 3))
assert counts == {0:2, 1:16, 2:50, 3:80, 4:76, 5:32}
assert mesh([-1] + [3]*7) == [(0.25,0,0), (0,0,0.25), (0,0.25,0)]
assert lib.polygonize742((c.c_float * 8)(float("nan")), 0, (c.c_float * 45)()) == -1

faces = Counter()
for i in range(6):
    normal = (c.c_float * 3)()
    assert lib.direction742(i, normal) == 0
    assert list(normal) == [(1 if i < 3 else -1) if j == i%3 else 0 for j in range(3)]
    face = (c.c_float * 12)()
    assert lib.box_face742(i, (c.c_float*3)(1,2,3), face) == 0
    quad = [tuple(face[j:j+3]) for j in range(0, 12, 3)]
    assert len(set(quad)) == 4
    for a, b in zip(quad, quad[1:]+quad[:1]):
        assert sum(x != y for x,y in zip(a,b)) == 1
        faces[tuple(sorted((a,b)))] += 1
assert len(faces) == 12 and set(faces.values()) == {2}
assert lib.direction742(6, normal) == -1
assert lib.box_face742(6, normal, face) == -1

# Independent end-to-end fixture. Radius avoids vertices exactly on the surface.
vertices, triangles, edges = {}, [], Counter()
for origin in product(range(-8, 8), repeat=3):
    samples = [sum((a+b)**2 for a,b in zip(origin, corner))-7.25**2 for corner in corners]
    points = mesh(samples)
    indices = []
    for point in points:
        key = tuple(round(a+b, 5) for a,b in zip(origin, point))
        indices.append(vertices.setdefault(key, len(vertices)+1))
    for i in range(0, len(indices), 3):
        triangle = indices[i:i+3]
        triangles.append(triangle)
        edges.update(combinations(sorted(triangle), 2))
assert set(edges.values()) == {2}
assert len(vertices)-len(edges)+len(triangles) == 2
print("256 cases, six box faces and directions passed. Sphere:", len(vertices), "vertices,", len(triangles), "triangles")
if len(sys.argv) > 2:
    with Path(sys.argv[2]).open("x", encoding="ascii") as output:
        for vertex in vertices:
            print("v", *vertex, file=output)
        for triangle in triangles:
            print("f", *triangle, file=output)
