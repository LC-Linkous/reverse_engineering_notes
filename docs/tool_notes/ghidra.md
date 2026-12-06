# Ghidra

A reverse engineering suite from the NSA: disassembler, decompiler, and
analysis tools for many processor types, with a project database for your
notes and renames.

| | |
| --- | --- |
| **Category** | [Disassemblers & Decompilers](../../README.md#disassemblers--decompilers) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS, Linux (needs a 64-bit JDK) |
| **Official docs** | [ghidra-sre.org](https://ghidra-sre.org/), and **Help → Contents** inside Ghidra |

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#ghidra). There's no installer: unzip
it and run `ghidraRun` (or `ghidraRun.bat`).

## First steps

1. **File → New Project → Non-Shared Project**.
2. **File → Import File**, accept the detected format, and double-click the
   file to open it in the CodeBrowser.
3. Say **Yes** to analysis, with the default analyzers.

Then:

| To | Do |
| --- | --- |
| See all text in the program | **Window → Defined Strings** (double-click to jump) |
| Find functions | **Symbol Tree** on the left, or **Window → Functions** |
| Read code as C | Click in a function; the **Decompiler** window follows |
| Find where something is used | Right-click → **References → Show References to** |
| Rename a function or variable | Click it, press **L** |
| Change a variable's type | Click it, press **Ctrl+L** |
| Go to an address | Press **G** |
| Change an instruction | Right-click it in the Listing → **Patch Instruction** |
| Save a patched program | **File → Export Program**, format **Original File** |

Renaming as you understand things is the main skill: a stripped function
full of `FUN_00101189` and `param_1` becomes readable one name at a time.

## Common problems

| Symptom | Fix |
| --- | --- |
| "Unable to find a supported JDK" | Install the full JDK (not a JRE) of the version your Ghidra needs; check `javac -version` |
| The decompiler shows `undefined4`, `param_1`, `local_10` | Normal before you've renamed and retyped anything |
| Exported program is unchanged | Export with format **Original File**, not as a Ghidra file |
| Very slow first analysis on Windows | Antivirus scanning Ghidra's folder; on lab machines, exclude it |

## Used in

- [crackme-ghidra](../../src/crackme-ghidra/)
