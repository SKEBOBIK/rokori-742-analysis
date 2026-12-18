# Build 742 · camera, software rendering and joint animation

The read-only EXE scan identified names including Camera, FieldOfView,
WorldToViewportPoint, Motor6D, AnimationTrack and NumberPose. The DLL had no
exact matches in this scan. No protected code was unpacked or executed.
The original CPU renderer and animation update functions were not recovered.

## What comes from the files

* The extracted GLSL fragment 00032783 supplies the color blend and exponential
  attenuation in fade742. Its parameter vector is slope, bias, subtraction.
  The vertex fragment 00032db8 supplies the directional lighting and squared
  RGB scaling in shade742. Pass the already transformed normal and unit light
  direction. These are separate expressions from different programs.
* render742.json records both shader hashes and decoded object properties.
  The 24 cameras include vertical field values from 5 to 70 degrees.
  Two cameras lack a serialized field-of-view mode. The test assumes vertical
  degrees for all cameras.
* The 153 Motor6D records include joint bind transforms. The two EyesOpenClose
  clips from the MakeupEnvironment scenes each have five keyframes and four
  facial channels. NumberPose.group stores the original intermediate folder
  reference and parent points to the enclosing pose. No walk cycle is inferred.

## Reconstruction choices

Camera742.view is the camera's world transform, with a row-major rotation,
Y up and forward along negative Z. project742 returns pixel coordinates and
positive depth. It rejects points before the near plane and allows off-screen
coordinates. triangle742 accepts three world positions and a flat packed color.
Supply width times height pixels and float depths initialized to positive infinity.
The return value counts successful depth writes, or -1 for invalid arguments.
The rasterizer uses clipped triangles, two-sided coverage and reciprocal depth.
It has no texture sampling, GPU backend or original graphics API dependency.

Use joint742 for parent × C0 × pose × inverse(C1), with rigid frames.
blend742 interpolates unit XYZW quaternions on the shortest arc. sample742
linearly samples increasing scalar keys, with optional looping. These algorithms
are independent implementations. The tests compare against geometric invariants,
serialized values and selected shader formulas, without a running client.

## Reproduce on Windows x64

Use Zig 0.13.0 and 64-bit Python 3.12. The checked-in fixtures suffice for testing.

```powershell
zig cc -std=c17 -O2 -Wall -Wextra -Werror -shared Render742.c -o Render742.dll
python test_render742.py Render742.dll
```

Optional fixture regeneration uses physics_data742.py, pefile and the archive
from inspect742.py. Use the same build and archive layout.

```powershell
python -m pip install pefile
python render_data742.py D:/reference/RokoriVersion742 D:/analysis/unpacked.zip render742.json
```
