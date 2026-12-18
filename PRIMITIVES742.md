# Client 742 · static reconstruction

The Windows x64 EXE exports two data objects, both initialized to 1:
`AmdPowerXpressRequestHighPerformance` and `NvOptimusEnablement`.
The original EXE supplied no verified function bodies for this build.
The DLL contains 2,151 unwind records. Such records can cover fragments
and do not give a count of complete source functions.

The table identifies the selected DLL spans by the first 16 hexadecimal
digits of SHA-256 over each span. Names and C types are inferred.

| SHA-256 prefix | Bytes | Copies | C interpretation |
|---|---:|---:|---|
| 25b23c83d168ccbe | 16 | 3 | Forward byte copy using REP MOVSB |
| c505f53d99247f6d | 221 | 2 | Backward vector copy path, modeled for destination above source |
| b8721ef30a9f19d1 | 16 | 1 | Byte fill with a caller-provided return value |
| 2d2c7c970e0e0dd3 | 144 | 1 | First matching byte within a bounded range |
| 02e099bfa41607ef | 168 | 1 | Byte length to the first zero |
| bb25b7df06bab2db | 199 | 1 | Unsigned byte comparison with normalized result |
| ae61400b86201d06 | 125 | 1 | Bounded string comparison stopping at zero |
| e85202cdcb431cf8 | 16 | 1 | Read x86 MXCSR |

These are scalar behavioral models. The backward path relies on an
incoming destination value outside the normal argument list. The C
model makes that argument explicit. The fill tail also relies on an
incoming register. The original calling context is unknown.

## Reproduce with Zig 0.13.0 and 64-bit Python on Windows

```powershell
zig cc -std=c17 -O2 -Wall -Wextra -Werror -shared ClientPrimitives742.c -o ClientPrimitives742.dll
python test_primitives742.py .\ClientPrimitives742.dll
```

Tests load only the rebuilt library and compare against expected results
on synthetic buffers. They check the data exports and reserved MXCSR bits.
Neither original image is loaded or executed. No loader, game runtime,
authentication or anti-tamper behavior is included. This library cannot
replace either client file.
