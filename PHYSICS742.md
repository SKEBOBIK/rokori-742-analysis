# Build 742 · movement and collision model

The static scan found 16 selected property names in the EXE read-only
data and none of those exact strings in the DLL. Names alone do not link
numeric literals to fields. The values in physics742.json come from decoded
INST and PROP chunks in the local model archive made by inspect742.py.
Neither binary yielded a confirmed solver implementation. This module is
an independent simulation using the observed data. No original binaries
are loaded, executed or patched.

## Evidence

13 serialized Humanoid objects agree on WalkSpeed 16, JumpPower 50,
UseJumpPower true, JumpHeight approximately 7.2 and MaxSlopeAngle 89.
HipHeight varies by rig and remains separate from collision extents.
Eight Workspace instances specify gravity near 196.2, while Mobile.rbxl
uses zero. Of 866 CanCollide flags, 259 are true. Friction and Elasticity
samples include 0.3 and 0.5. Callers supply surface coefficients.

## Build and verify on Windows x64

Use Zig 0.13.0 and 64-bit Python 3.12 from the repository root.

```powershell
zig cc -std=c17 -O2 -Wall -Wextra -Werror -shared Physics742.c -o Physics742.dll
python test_physics742.py Physics742.dll
```

Optional evidence regeneration with pefile and the unpacked chunk ZIP:

```powershell
python physics_data742.py D:/reference/RokoriVersion742 D:/analysis/unpacked.zip physics742.json
```

## API and assumptions

Use Physics742.h. Positions are box centers with Y up. Supply non-overlapping
initial boxes, positive half extents and a time interval in (0,1] seconds.
physics742 integrates a moving box against stationary axis-aligned boxes.
move742 accepts X/Z input and jump button state. Both return 1 on success,
0 on invalid input or contact iteration exhaustion, preserving state on failure.
walkable742 tests a supplied surface normal separately. The solver has no
sloped geometry, angular dynamics, articulated rigs or network prediction.

Model choices include at most 1/240 second per substep, midpoint gravity,
linear sweeps within each substep, axis contact resolution, tangential friction
and restitution for free bodies. The character slides, stops at ceilings,
normalizes diagonal input and jumps on a rising edge. It uses direct horizontal
speed control even in the air. Surface response is approximate at impacts.

The synthetic tests observed apex heights of 6.3710 and 7.2000 for the power
and height modes. Tests include a 0.01-unit wall at 100,000 units/s, disabled
collisions, floor contact, ceiling contact, rebound, sliding, zero gravity,
invalid input and a held jump button. They establish internal model behavior.
No live client comparison was performed.
