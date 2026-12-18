# Native partial reconstruction of RokoriPlayerBeta.exe

The Windows x64 build runs without a Rokori installation. It implements
resource verification, comparison and selected startup checks. It cannot
start a game, authenticate users, install patches or update itself.
It has no dependency on the companion or .NET.

## Rebuild

Use Python 3.12 and Zig 0.13.0 on Windows. The reference build is needed
only at build time to supply its RKA2 data. The build verifies its SHA-256,
copies just the resource into a new PE and runs verification before publishing
the executable. Choose an empty output directory outside any installation.

```powershell
python build742.py D:\reference\RokoriPlayerBeta.exe D:\tools\zig.exe .\release
python test742.py .\release\RokoriPlayerBeta.exe
.\release\RokoriPlayerBeta.exe --list
```

Run without arguments or with `--verify` to validate all embedded payloads.
`--compare` reads AppSettings.xml and compares files relative to the working
directory. A successful comparison means the inventory was processed, even
when local files differ or are absent. It never writes to those paths.

## Mapping to pseudocode.c

* FUN_14000a950 → resources, take, number, digest, file_digest. The original
  swap operation is omitted. Matching baseline and alternate hashes share a
  counter. Unreadable and missing files share a counter.
* FUN_140009090 → settings. Reads the BaseUrl element from the first 16 KiB.
* FUN_140012410 → wmain prefix recognition. A recognized scheme returns 3
  without processing the session. Unknown options return 2.

The C source replaces selected decompiler expressions with named data types,
bounds checks and Windows APIs. The original Ghidra export remains a reference.
The inventory and tests cover this particular build only.
