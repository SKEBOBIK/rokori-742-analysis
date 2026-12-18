# Build the reconstructed resource module

This partial C# port of the RKA2 reader in FUN_14000a950 targets .NET 8.
It reads the original executable as data. It does not launch a game, modify
the installation, download updates or implement the missing launcher entry point.

From the repository root on Windows with the .NET 8 SDK installed, run

```powershell
dotnet build .\Rokori742.Resources.csproj -c Release
.\bin\Release\net8.0\Rokori742.Resources.exe "D:\path\to\RokoriPlayerBeta.exe"
```

The program accepts only the build identified in README.md. For each entry,
the second 64-byte ASCII field after the path equals the SHA-256 of the
payload. The program checks all entries before printing TSV rows.

Verified on Windows with SDK 8.0.100. The Release build produced zero warnings
and zero errors. All 149 digests matched and the output matched resources.tsv
line by line in the original order. A different file returned status 1 and
missing arguments returned status 2. Functional tests cover the reader only.
