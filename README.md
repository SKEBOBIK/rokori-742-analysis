# Rokori 742 · Windows launcher

Independent static analysis of `RokoriPlayerBeta.exe` (62,477,824 bytes).
SHA-256 `fcebc798a5e1fee2295d2c752e3440e4ea1b2a2d2c812ada42fd43a1f2222031`.

The executable contains a 305,152-byte raw code section and a 61,966,686-byte
RKA2 resource (RT_RCDATA, ID 2). The separate Roblox client and DLL are outside
the scope of this analysis.

## Reproduce the inventory

Run `python rka2.py RokoriPlayerBeta.exe` with Python 3.10+ and the matching build.
The reader checks the executable hash and consumes the entire resource.
The 149 records include 142 PNG images, three RBXM models, two fonts and two
checksum files. Each row of resources.tsv gives the path, number of 64-byte
metadata blocks, payload size and independently computed SHA-256.

The reconstructed layout uses little-endian integers. The header contains
the four bytes RKA2 and a 32-bit record count. Each record contains a 16-bit
path length, UTF-8 path, 128 metadata bytes, an 8-bit block count, that many
64-byte blocks, a 32-bit payload length and the payload. The reader skips
the metadata without assuming its cryptographic meaning.

## Scope

The Python implementation is a reconstruction tested on this build. Generated
C-like pseudocode is for reading only. Type guesses, symbols and control flow
may be inaccurate. Original project files, executable binaries, asset payloads
and browser profile data are excluded.
