# ILSpy

Decompiles .NET programs (`.dll` and `.exe` files built from C#, VB.NET, or
F#) back into readable C#, and shows their metadata and resources.

| | |
| --- | --- |
| **Category** | [Disassemblers & Decompilers](../../README.md#disassemblers--decompilers) |
| **Cost** | Free, open source (MIT) |
| **Platforms** | Windows (the app); Windows, macOS, and Linux (VS Code extension, `ilspycmd`) |
| **Official docs** | [github.com/icsharpcode/ILSpy](https://github.com/icsharpcode/ILSpy) and its wiki |

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#net-runtime-and-ilspy).

## First steps

1. **File → Open** the `.dll` or `.exe`. (Not the `.runtimeconfig.json`
   or `.deps.json` next to it.)
2. Click the assembly name: its attributes (version, target framework,
   company) and references appear on the right.
3. Expand the namespaces and classes; click a method to see its code.

| To | Do |
| --- | --- |
| Find where something is used | Right-click it → **Analyze** (callers, reads, writes) |
| Search for a string, class, or member | **View → Search** (Ctrl+Shift+F) |
| See and save embedded resources | Expand **Resources** under the assembly; right-click → **Save** |
| See the IL instead of C# | Change the language box in the toolbar from **C#** to **IL** |
| Export everything as a project | Right-click the assembly → **Save Code** (writes a `.csproj`) |

From the command line:

```
ilspycmd BenchScope.dll                   # the whole assembly as one C# file
ilspycmd -p -o out BenchScope.dll         # a project folder you can open or rebuild
ilspycmd -l c BenchScope.dll              # list the classes
```

## Reading the results

- Names of classes, methods, fields, and types come back as written. Local
  variable names don't (they're only in the `.pdb`), so you'll see `num`,
  `text`, `array`.
- Compiler-generated code (lambdas, `async`, iterators, `switch` on
  strings) can look odd. Switch the decompiler settings to an older C#
  version to see what it's made of.
- Obfuscated programs have meaningless names and scrambled control flow;
  [de4dot](https://github.com/de4dot/de4dot) undoes many obfuscators.
- ILSpy only reads. To edit and save a program, or step through it in a
  debugger, use [dnSpyEx](https://github.com/dnSpyEx/dnSpy) (Windows).

## Common problems

| Symptom | Fix |
| --- | --- |
| "This file does not contain a managed assembly" | It's a native program (C/C++); use Ghidra. Or a single-file .NET app: extract it first |
| ILSpy won't start on Windows | Use the `selfcontained` download, or install the .NET desktop runtime it asks for |
| Code is all `\u0001`-style names | It's obfuscated; try de4dot first |

## Used in

- [dotnet-ilspy](../../src/dotnet-ilspy/)
