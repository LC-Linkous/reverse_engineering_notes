# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `src/` | The original C# source and project (`Program.cs`, `BenchScope.csproj`) |
| `src/make_resource.py` | Makes `src/Resources/cloud.bin` (needs `cryptography`) |
| `keygen.py` | License key generator: `python solution/keygen.py "Your Name"` |
| `decrypt_resource.py` | Decrypts the saved resource: `python solution/decrypt_resource.py <file>` |

## Rebuilding the app

Needs the .NET 8 SDK. The project uses no NuGet packages, and `nuget.config`
clears the package sources so it builds offline. The build is deterministic,
so the result should match `../app/SHA256SUMS`.

```
cd solution/src
python make_resource.py          # only if you change the cloud settings
dotnet build -c Release
```

Copy `BenchScope.dll`, `BenchScope.runtimeconfig.json`, and
`BenchScope.deps.json` from `bin/Release/net8.0/` to `../../app/`.

## Answers

1. **3.2.1** (assembly version 3.2.1.0, shown by the app), and the
   informational version **3.2.1+4f9c2e1**. The part after the `+` is a
   short git commit hash: the .NET SDK adds it by default.
2. `C:/Users/mkowalski/source/repos/BenchScope/BenchScope/obj/Release/net8.0/BenchScope.pdb`.
   A Release build, made in Visual Studio's default projects folder on
   Windows, by a user named **mkowalski**. Build paths in shipped programs
   regularly leak usernames, project names, and internal folder structure.
3. Class and namespace names, `BenchScope.Resources.cloud.bin`, and the
   version show up with plain `strings`. The messages the program prints
   (`Usage:`, `Invalid license key.`) only show up with `strings -el`:
   .NET stores string literals as UTF-16 in the `#US` heap. The service
   password doesn't show up either way (question 8).
4. .NET 8 (`TargetFramework` attribute `.NETCoreApp,Version=v8.0`). It
   references System.Runtime, System.Console, System.Linq, and
   System.Security.Cryptography; the last one is a hint that there's
   encryption inside.
5. `BenchScope.Program` (the command line), `AppInfo` (the version),
   `Licensing` (key checks), `CloudConfig` (reads the encrypted resource),
   and `ServiceMenu` (the hidden option).
6. .NET compiles to CIL, a stack-based bytecode that keeps the class,
   method, field, and type names, plus the types of every value. A native
   compiler throws all of that away and optimizes heavily; the JIT does
   .NET's optimizing at run time, so the bytecode stays close to the source.
   Only local variable names are lost (they're in the PDB, which isn't shipped).
7. **`--service <password>`**: "SERVICE MODE: calibration tables unlocked,
   all channel limits off."
8. **`cal1brate-ONLY`**. It's stored as a byte array (`ServiceMenu.Secret`),
   each byte XORed with 0x5A, and decoded at run time. The bytes aren't
   text, so `strings` misses them; the decompiler shows the array and the
   XOR in one line.
9. `BSP-AAAA-BBBB-CCCC`, in hex:
   1. Normalize the name: trim, uppercase, remove all whitespace.
   2. Hash `"BenchScope|" + name` (UTF-8) with **FNV-1a 32-bit** (offset
      2166136261, prime 16777619).
   3. AAAA = the top 16 bits of the hash.
   4. BBBB = the bottom 16 bits XOR 0x1F2E.
   5. CCCC = a checksum over the 8 characters of AAAA and BBBB:
      `sum = (sum * 31 + char) & 0xFFFF`.
10. Neither: normalizing uppercases and strips all whitespace, so
    "Ada Lovelace", "ada  lovelace", and "ADALOVELACE" share a key
    (`BSP-7F8F-129E-B0CA`).
11. See `keygen.py`.
12. `BenchScope.Resources.cloud.bin`, 208 bytes, read by `CloudConfig.Load()`,
    which is only called after a valid license (`--cloud-status`).
13. **AES-128-CBC**. The key is the first 16 bytes of
    SHA-256(`"BenchScope-3.2.1"`), from the app's own version; the IV is
    the resource's first 16 bytes. Everything needed to decrypt it is in
    the program.
14. ```
    endpoint=https://telemetry.benchscope.invalid/v2/upload
    api_key=bsk_live_7Qm2xV9pL4tR8wZ1cN6hJ3eK
    interval_min=15
    # TODO(mk): rotate this key before 3.3, it's the same one the 3.0 beta used
    ```
    A live API key shared by every copy of the app (and reused since the
    beta). Anyone can extract it and call the telemetry API as BenchScope.
    The program has to decrypt it to use it, so the key to the key is always
    in the program: encryption here only slows people down.
15. Licensing: check licenses on a server (or sign them with a private key
    the app can't see, and verify with the public key in the app, so a
    keygen is impossible without the vendor's private key; patching the
    check still works). Cloud: give each user or installation its own
    credential, issued after sign-in, with limited rights and easy to
    revoke; never a shared key in the binary. An obfuscator renames
    classes and methods, encrypts strings, and scrambles control flow, so
    this takes longer, but the program still has to run, so the logic and
    the secrets are still there for a determined analyst (and tools like
    de4dot undo many obfuscators).

## Teaching notes

- Pair with crackme-ghidra: the same "find the password, make a key, patch
  the check" tasks take minutes here and much longer in native code. That
  contrast is the lesson.
- If students have only macOS or Linux, `ilspycmd -p` (needs the .NET SDK)
  and the VS Code extension both work; the GUI ILSpy is Windows-only.
- The service password check is a plain `!=` comparison, so the stretch goal
  (patching with dnSpyEx) can also target `ServiceMenu.Enter`.

## What was tested

| Check | Result |
| --- | --- |
| Build with .NET SDK 8.0.134 (offline, no packages); rebuild gives the same SHA-256 | Works; deterministic |
| `dotnet BenchScope.dll` with `--help`, `--status`, `--activate` (good and bad keys, case and spacing), `--cloud-status`, `--service` | Works, Linux, .NET 8 runtime |
| `keygen.py` keys accepted by the app | Works |
| Resource extracted (`monodis --mresources`) and decrypted with `decrypt_resource.py` | Works |
| `strings` / `strings -el` results in questions 2–3 | Checked |
| ILSpy, ILSpy for VS Code, `ilspycmd`, dnSpyEx | **Not run** (couldn't be downloaded in the build environment); the IL was checked with `monodis` |
| Windows, macOS | Not run |
