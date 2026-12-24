# R15-plus hierarchy and camera head transforms

Run animation_data742.py after trees742.py with the same arguments. It reads
local model chunks and XML. The 275 Animation objects reference 92 distinct
numeric IDs. These are references only. No external clips were fetched.
All 24 camera subjects are null in these serialized scenes.

The R15-plus model joins 37 bones and 15 kinematic constraints into one tree.
Attachment parents can themselves be bones, including Chest and both clavicles.
Treat each bone as a local CFrame followed by an animation transform.
For constraints use the two attachment frames around the supplied transform.

deformation742 computes posed world times inverse bind world for each node.
Supply complete local pose transforms, distinct buffers and initialized roots
in both world arrays. The matrices can move bind-space points. Vertex weights
and the original CPU skinning algorithm are not recovered. headview742 assumes
the head translation is multiplied by HeadScale before camera composition.
Both functions are independent implementations tested with synthetic motion.

Build Render742.dll with its import library first using RENDER742.md.
On Windows x64 with Zig 0.13 and Python 3.12:

    zig cc -ffreestanding -std=c17 -O2 -Wall -Wextra -Werror -c Rig742.c -o RigCheck.obj
    zig cc -ffreestanding -std=c17 -O2 -Wall -Wextra -Werror -c Deform742.c -o Deform742.obj
    zig lld-link /dll /noentry /out:Deform742.dll RigCheck.obj Deform742.obj Render742.lib
    python test_deform742.py Render742.dll Deform742.dll

The regression suite checks 53 nodes against four basis points per node.
The rest pose moves none. Rotating LeftWrist moves 16 nodes, Spine moves 42,
and LeftHandPinky1 moves three. Head translation tests use all 24 camera frames.

A static search for NUL-delimited ASCII strings in .rdata found AnimationConstraint,
Bone, HeadScale, HeadLocked, AnimationRigData, Attachment0, Attachment1 and
IsKinematic in RobloxPlayerBeta.exe. None matched in RobloxPlayerBeta.dll.
These names do not establish which functions implement the behavior.
