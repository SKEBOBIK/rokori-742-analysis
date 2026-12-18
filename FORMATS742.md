# Build 742 file analysis

Use Python 3.12 with the original version directory and a fresh output directory.
The inventory uses relative paths. The browser profile is excluded.

```powershell
python -m pip install zstandard lz4 pefile
python inspect742.py D:\reference\RokoriVersion742 D:\analysis\742
```

The reference run hashed 3,166 files. It read 52 binary and six XML models
and places, counting 87,189 instances. Each binary model was checked against
its instance count and end marker. The ZIP contains 14,466 decoded chunks,
149 RKA2 payloads and 7,360 shader candidates. CRC verification passed.
Shader boundaries are inferred from signatures, DXBC lengths, text terminators
and SPIR-V instructions. Shader compilation and runtime behavior are untested.
Model chunks remain serialized data. The ZIP is generated locally.

The scanner also inventories PE sections, PNG and DDS dimensions, mesh headers,
JSON documents and the certificate count. Executables are read as files.
The original browser session and installation are not required for the native
resource check. Game execution still requires the separate game client.
