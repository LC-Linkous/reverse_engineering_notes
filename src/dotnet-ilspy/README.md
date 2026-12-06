# .NET Decompiling with ILSpy

BenchScope Pro is a (made-up) oscilloscope app written in C#. You have the
program but not its source. .NET programs keep almost everything a
decompiler needs, so you can get very close to the original source back.
Use that to find a hidden service password, write a license key generator,
and pull an encrypted API key out of the program's resources.

| | |
| --- | --- |
| **Topic** | Code Analysis → Software ([README](../../README.md#software)) |
| **Gear** | None; the program is included |
| **Software** | [ILSpy](https://github.com/icsharpcode/ILSpy) (or another .NET decompiler), the [.NET runtime](https://dotnet.microsoft.com/download) 8 or newer, Python 3 |
| **Time** | 1–1½ hours |

> **Scope.** The program is written for this exercise. Decompiling software
> you don't own, or using a key generator on it, can break its license
> terms and the law (in the US, the DMCA). Keep to programs you're allowed
> to analyze.

> **Spoilers.** [`solution/`](solution/) has the answers, the original
> source, a key generator, and a resource decryptor. Leave it closed until
> you've tried.

## What you will learn

- Why .NET (and Java) programs decompile so well compared with C or C++
- What an assembly's metadata gives away: versions, build paths, namespaces
- How to read decompiled code to find a hidden option and a "hidden" password
- How to turn a license check into a key generator
- How to find and decrypt an embedded resource, and why secrets in a
  client program are never secret

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux).

### Software

| What | Version | Get it |
| --- | --- | --- |
| .NET runtime | 8 or newer | [dotnet.microsoft.com/download](https://dotnet.microsoft.com/download). To run the app. Windows: the installer; macOS: the installer or `brew install dotnet`; Linux: `sudo apt install dotnet-runtime-8.0` (Ubuntu) or Microsoft's instructions |
| A .NET decompiler | See below | Pick one |
| Python | 3.8 or newer | For step 6, with `cryptography` from `requirements.txt` |

| Decompiler | Runs on | Notes |
| --- | --- | --- |
| [ILSpy](https://github.com/icsharpcode/ILSpy/releases) | Windows | The usual choice. The "selfcontained" zip needs no install |
| [ILSpy for VS Code](https://marketplace.visualstudio.com/items?itemName=icsharpcode.ilspy-vscode) | Windows, macOS, Linux | ILSpy's engine inside VS Code; open the DLL from its panel |
| `ilspycmd` | Windows, macOS, Linux | Command line: `dotnet tool install -g ilspycmd` (needs the .NET SDK), then `ilspycmd -p -o out app/BenchScope.dll` writes a whole project |
| [dnSpyEx](https://github.com/dnSpyEx/dnSpy/releases) | Windows | Also edits and debugs; used in the stretch goal |
| [JetBrains dotPeek](https://www.jetbrains.com/decompiler/) | Windows | Free |

### Before you start

- [crackme-ghidra](../crackme-ghidra/) does the same kinds of tasks on a
  compiled C program. Doing both shows the difference between native code
  and .NET.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/dotnet-ilspy
```

### 2. Run it

```
cd app
dotnet BenchScope.dll
dotnet BenchScope.dll --status
dotnet BenchScope.dll --activate "Your Name" BSP-0000-0000-0000
```

Expected output: the banner and usage, "not activated", then "Invalid
license key." `app/SHA256SUMS` has the DLL's checksum if you want to check
your download.

### 3. Look before decompiling

Run `strings` on `BenchScope.dll` (Git Bash or WSL on Windows; or open it in
a hex editor). .NET stores most text as UTF-16, so also try `strings -el`.
Questions 1–3 go with this step.

### 4. Open it in a decompiler

Open `app/BenchScope.dll`. In ILSpy: **File → Open**, then expand the
assembly in the tree. Click the assembly itself for its attributes and
references, and expand the namespace for the classes. Questions 4–6 go
with this step.

### 5. Read the code

Find out what each command-line option does, including any that `--help`
doesn't list. Then work through the license check. Questions 7–11 go with
this step.

### 6. Get the resource

In ILSpy, expand **Resources** under the assembly, select the resource, and
save it (right-click → **Save**). With `ilspycmd -p`, it's written to the
output folder. Find the code that reads it, and reproduce its decryption in
Python:

```
pip install -r requirements.txt
```

Questions 12–14 go with this step.

## Questions

**Before decompiling**

1. What version is the app? There are two version strings; what does the
   part after the `+` look like it is?
2. Find the `.pdb` path. What does it tell you about how and where the app
   was built?
3. Which strings from the program's output can you find with `strings`, and
   which can't you? Why?

**The assembly**

4. What .NET version does it target, and what does it reference?
5. What namespaces and classes are there? What do their names suggest each
   one does?
6. Why does decompiled C# look so much like real source code, when Ghidra's
   output for a C program doesn't?

**The code**

7. Which command-line option isn't in `--help`? What does it need?
8. What's the service password? How is it stored, and why doesn't it show up
   in `strings`?
9. What format does a license key have? Walk through how a key is made from
   a name, step by step.
10. Does the name's case or spacing matter? Why?
11. Write a key generator in Python, and activate the app with your own
    name.

**The resource**

12. What's the resource called, and what reads it?
13. How is it encrypted? Where do the key and the IV come from?
14. Decrypt it. What's inside, and why is shipping it in the app a problem
    no matter how well it's encrypted?

**The point**

15. How would you design licensing and the cloud API key so this demo
    doesn't work? What would an obfuscator (such as ConfuserEx or Dotfuscator)
    change, and what wouldn't it?

<details>
<summary>Hints</summary>

- 2: `strings app/BenchScope.dll | grep -i pdb`
- 3: Look for `Usage:` with and without `-el`.
- 8: Look for a byte array and the operation applied to each byte. Copy the
  array into Python.
- 9: The salt is a string constant, the hash is a well-known 32-bit one
  (look up its two magic numbers), and the last group is computed from the
  first two.
- 13: The key comes from a hash of a string that includes something you
  found in question 1.

</details>

**Stretch goals**

- In dnSpyEx (Windows), edit `Licensing.Check` to always return `true`,
  save the module, and run the patched DLL. Compare with patching a native
  program in crackme-ghidra.
- Rebuild the app from your decompiled project with the .NET SDK
  (`ilspycmd -p` output plus `dotnet build`).
- Run an obfuscator over the original source in `solution/src/` and decompile
  the result.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `You must install or update .NET to run this application` | Install the .NET runtime, 8 or newer |
| `dotnet: command not found` | The runtime isn't on PATH; open a new terminal after installing |
| ILSpy shows only "Invalid metadata" or nothing | You opened `BenchScope.runtimeconfig.json` or `.deps.json`; open `BenchScope.dll` |
| ILSpy on macOS/Linux | The main ILSpy app is Windows-only; use the VS Code extension or `ilspycmd` |
| `ModuleNotFoundError: cryptography` | `pip install -r requirements.txt` |
| Decrypting gives a padding error | Wrong key: check the exact string that's hashed, and which bytes of the hash are used |

## Files

| File | Purpose |
| --- | --- |
| `app/BenchScope.dll` | The program |
| `app/BenchScope.runtimeconfig.json`, `app/BenchScope.deps.json` | Tell `dotnet` how to run it (not part of the analysis) |
| `app/SHA256SUMS` | Checksum of the DLL |
| `requirements.txt` | `cryptography`, for decrypting the resource in Python |
| `solution/` | Answers, the original source, a key generator, and a resource decryptor |
