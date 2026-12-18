# Geometry reconstruction · Windows build 742

The read-only data in RobloxPlayerBeta.exe contains a 4,096-byte
Marching Cubes triangle table. Its SHA-256 is
`19bf7699e214903d72c94c296546f2e31337d637a1e4b118c3108a0f428e809b`.
All 256 rows consist of edge triples padded with -1. A separate table
contains six quads followed by six Cartesian directions. No caller or
specific gameplay subsystem was identified. The DLL scan yielded no
additional confirmed engine routines.

The table generator derives each edge's endpoints from the two single-corner
cases that contain that edge. The C code reconstructs an interpretation of
these data. Cyclic XYZ corner placement, linear interpolation, strict
less-than classification, box bit ordering, input validation and ABI are
implementation choices. Face indices and direction indices are independent.
The original executable instructions were not recovered. This module is
for geometry calculations only.

## Windows x64 build

The header is included. To reproduce it from the supplied image with Python
and pefile, use the following optional PowerShell commands.

```powershell
python -m pip install pefile
python geometry_tables742.py D:\reference\RobloxPlayerBeta.exe | Set-Content -Encoding ascii geometry742.h
```

Build and run with Zig 0.13.0 and 64-bit Python. Use a fresh OBJ filename.

```powershell
zig cc -std=c17 -O2 -Wall -Wextra -Werror -shared Geometry742.c -o Geometry742.dll
python test_geometry742.py .\Geometry742.dll sphere.obj
```

The test checks all masks against independent cube-edge crossings, triangle
counts, a non-midpoint intersection, six face loops and six direction vectors.
The sphere fixture has 1,014 vertices and 2,024 triangles. After rounding to
five decimal places, every undirected edge occurs twice and V-E+F equals 2.
This checks one closed fixture. It does not establish a general solution
to ambiguous neighboring cells or equivalence to the original engine.
