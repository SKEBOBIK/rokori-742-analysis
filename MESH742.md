# Indexed mesh rendering for build 742

The standalone set contains 43 version 2.00 meshes and two version 4.01 meshes.
The latter end with six increasing face offsets starting at zero and ending
at the face count. Interpreting adjacent offsets as detail levels produces
five independently drawable meshes per file. No bone weight block is present
in these layouts. In the binary models 27 of 301 MeshPart records declare
HasSkinnedMesh. All 27 refer to external assets. The XML records are excluded
from that count. No external assets are downloaded.

This C reconstruction reads the observed layouts from immutable memory and
calls triangle742 with constant color. It does not interpret texture or tangent
data. The caller retains the original byte buffer through the last draw.
Discard the output structure after parse failure. The implementation is x64 only.

Build Render742.dll and Render742.lib per RENDER742.md, then run with Zig 0.13
and Python 3.12. Supply the actual version path and optional inspect742 archive.
The optional reference check requires pefile.

    zig cc -ffreestanding -std=c17 -O2 -Wall -Wextra -Werror -c Mesh742.c -o Mesh742.obj
    zig lld-link /dll /noentry /out:Mesh742.dll Mesh742.obj Render742.lib
    python test_mesh742.py Render742.dll Mesh742.dll D:/reference/RokoriVersion742 D:/analysis/unpacked.zip

mesh742.json records the file digest, vertex count, byte stride and pairs of
[triangle count, covered pixels] for each level. The 128 by 128 test camera
looks down negative Z at the bounding box center with 60 degree vertical FOV.
All 53 draws produced nonempty coverage with matching finite depth values.
Pixel counts are specific to this software renderer.
