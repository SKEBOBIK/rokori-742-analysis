# Packed vertex and environment stages

The two GLSL entries 00032db8 and 000338ab have compatible vec3 VARYING0
and VARYING1 interfaces. Their original runtime pairing is unverified.
The C implementation follows their main functions, with a CPU call boundary
at the environment texture lookup. It does not implement skeletal blending.
The 384 rows in CB1 provide three affine rows per instance via gl_InstanceID.

packed742 consumes eight unsigned bytes representing POSITION then NORMAL.
This format is assumed for the test. The shader receives floating inputs.
The two normal components are POSITION.w and NORMAL.x. The remaining three
NORMAL bytes encode color. Round intermediate products to float before
subtracting one to preserve the zero sign branch at code 127. GPU contraction
may differ. CB0 uses 61 vec4 entries, with clip coordinates computed as four
dot products. Lighting reuses shade742 and can differ by float rounding.

Pass interpolated eye vectors to request742 and supply the sampled linear RGB
for its direction and level to fragment742 along with interpolated color
and the returned fog factor. Alpha is always one and omitted from the result.
No real GPU comparison or environment sampling is performed.

On Windows x64 with Zig 0.13 and Python 3.12 build only this translation unit.
The last argument optionally verifies both shader digests from inspect742.py.

    zig cc -std=c17 -O2 -Wall -Wextra -Werror -shared Packed742.c -o Packed742.dll
    python test_packed742.py Packed742.dll D:/analysis/unpacked.zip

Tests cover all 65,536 packed normal pairs, all 128 instance slots, an invalid
slot, a nonsymmetric projection, sky rotation switches, fog and exposure.
