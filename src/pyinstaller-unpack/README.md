# PyInstaller Unpacking

BenchSync is a (made-up) tool that uploads bench readings to a cloud
service. It's written in Python but shipped as a single program, built with
PyInstaller, so there's no `.py` file to read. Take the program apart, get
the Python code back out, and find the API token, a forgotten staging
credential, and a hidden maintenance mode.

| | |
| --- | --- |
| **Topic** | Code Analysis → Software ([README](../../README.md#software)) |
| **Gear** | None; the program is included |
| **Software** | Python 3.13 (to read the bytecode), [pyinstxtractor](https://github.com/extremecoders-re/pyinstxtractor) |
| **Time** | About 1 hour |

> **Scope.** The program is written for this exercise. Unpacking someone
> else's program can break its license terms; keep to programs you're
> allowed to analyze.

> **Spoilers.** [`solution/`](solution/) has the answers, the original
> source, an extractor, and a PIN finder. Leave it closed until you've tried.

> **Windows and macOS.** `bin/benchsync` is a Linux program, so it only runs
> on Linux (or WSL). Everything else in this demo (listing, extracting, and
> disassembling it) only *reads* the file and works on any system. A
> Windows `.exe` built with PyInstaller comes apart the same way.

## What you will learn

- How PyInstaller packs a Python program: a loader, an archive, and a
  compressed library of modules (the PYZ)
- How to find and read an archive's table of contents from its "cookie"
- What a `.pyc` file is, and why bytecode is tied to one Python version
- How to read Python bytecode with `dis`, and when a decompiler helps
- Why "compiling" a Python program doesn't hide what's in it

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux).

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | **3.13** | [python.org/downloads](https://www.python.org/downloads/). The program was built with 3.13, and only 3.13 can load its bytecode. You can install it alongside another version; on Windows, run it as `py -3.13` |
| pyinstxtractor | 2.0 or newer | Download `pyinstxtractor.py` from [its repository](https://github.com/extremecoders-re/pyinstxtractor). It's a single script |
| A decompiler (optional) | | [PyLingual](https://pylingual.io/) (a website; upload a `.pyc`), or [pycdc](https://github.com/zrax/pycdc) (build from source). Support for 3.13 bytecode is incomplete in most decompilers, which is why this demo leans on `dis` |

`pyi_list.py` runs on Python 3.8 or newer; `pyc_dis.py` needs 3.13.

### Before you start

- Nothing required. [dotnet-ilspy](../dotnet-ilspy/) and
  [crackme-ghidra](../crackme-ghidra/) cover other kinds of compiled
  programs, if you want to compare.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/pyinstaller-unpack
```

### 2. Run it (Linux only)

```
chmod +x bin/benchsync
bin/benchsync --help
bin/benchsync --dry-run
bin/benchsync
```

Expected output: the help, five made-up readings, then "upload failed"
(the server address doesn't exist). On other systems, skip this step.

### 3. Look at the outside

```
file bin/benchsync
strings -n 8 bin/benchsync | grep -i -E "python|pyi|benchsync"
```

On Windows, use Git Bash or WSL for `file` and `strings`, or open the file
in a hex editor and search for text. Questions 1–3 go with this step.

### 4. List the archive

```
python pyi_list.py bin/benchsync
```

Expected output: the archive's location, the Python version, and a table
of 13 entries. Questions 4–6 go with this step.

### 5. Extract it

```
python pyinstxtractor.py bin/benchsync
```

(with `pyinstxtractor.py` saved in this folder). It writes
`benchsync_extracted/`, including `PYZ.pyz_extracted/` with the program's
modules as `.pyc` files. Run it with Python 3.13 so it can also read the
PYZ archive. Questions 7–8 go with this step.

### 6. Read the code

Disassemble the program's own modules (not the standard library ones):

```
python pyc_dis.py benchsync_extracted/benchsync_cli.pyc
python pyc_dis.py benchsync_extracted/PYZ.pyz_extracted/benchsync/config.pyc --consts
python pyc_dis.py benchsync_extracted/PYZ.pyz_extracted/benchsync/config.pyc
```

`--consts` lists each function's constants and names, which is often
enough; without it, you get the full bytecode. Try a decompiler too, and
compare. Questions 9–14 go with this step.

## Questions

**The outside**

1. What kind of file is it? Which strings give away that it's a PyInstaller
   program, and which Python version it uses?
2. Can you find the API address or anything else about BenchSync with
   `strings`? Why not?
3. The program is about 10 MB. What's taking up the space? (Come back to
   this after step 4.)

**The archive**

4. Where does the archive start in the file, and how did `pyi_list.py` find
   it? (Read the script.)
5. Which entry is the program's own entry point? Which entries are
   PyInstaller's? Which is the Python interpreter itself?
6. What's in the data file (`x`) besides `base_library.zip`? Why would the
   developer bundle it?

**The code**

7. How many modules are in the PYZ? Which ones are BenchSync's own?
8. Open the bundled data file. What's in it that shouldn't have shipped?
9. What does `benchsync_cli.pyc` do? Where's the real work?
10. What's the API address? How is the API token stored, and what is it?
    Decode it with Python.
11. Which command-line option doesn't appear in `--help`, and how is it
    hidden?
12. How does the maintenance mode check its PIN? What would you need to
    find the PIN?
13. Find the PIN. How long does it take?
14. What does a decompiler give you that `dis` doesn't? Where did it get
    things wrong or give up?

**The point**

15. The developer "compiled" BenchSync to protect the token and the PIN.
    What would actually protect them?

<details>
<summary>Hints</summary>

- 1: Search the strings for `MEI`, `_MEIPASS`, and `libpython`.
- 4: The cookie starts with the bytes `MEI\x0c\x0b\x0a\x0b\x0e`, and it's
  the last thing in the archive. On Linux the archive sits in an ELF section
  called `pydata` near the end of the file (`readelf -S`); on Windows it's
  appended to the very end of the `.exe`. Search from the end.
- 10: Look at the constants in `config.pyc`, then at what `api_token`
  does with them: one call, then a slice with a step of −1.
- 12: Look at the constants in `maint.pyc` and at which `hashlib` function
  `check_pin` calls. The PIN is six digits, and `run` says so.
- 13: Try all one million.

</details>

**Stretch goals**

- Write your own extractor: `pyi_list.py` finds the entries; decompress
  them with `zlib`, then read the PYZ's own table of contents (it's a
  `marshal`ed list at an offset given in the PYZ header).
- Build the program yourself from `solution/src/` with `build.sh`, change
  something, and see what changes in the archive.
- Look up PyInstaller's old `--key` option (bytecode encryption) and why it
  was removed.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `bin/benchsync: Permission denied` | `chmod +x bin/benchsync` |
| `version 'GLIBC_2.xx' not found` | The program needs glibc 2.17 or newer, so very old or musl-based Linux (Alpine) can't run it; skip step 2, the rest still works |
| `pyc_dis.py` says to use Python 3.13 | Bytecode only loads in the version that made it; install 3.13 and run `py -3.13 pyc_dis.py ...` (Windows) or `python3.13 pyc_dis.py ...` |
| pyinstxtractor warns that it can't extract the PYZ | It's running on a Python other than 3.13; rerun it with 3.13 |
| `No PyInstaller cookie found` | Wrong file, or a download that's incomplete (compare with `bin/SHA256SUMS`) |
| A decompiler crashes or prints partial code | Expected for 3.13 bytecode with many tools; use `pyc_dis.py` |

## Files

| File | Purpose |
| --- | --- |
| `bin/benchsync` | The program (Linux x86-64, PyInstaller 6.11.1, Python 3.13) |
| `bin/SHA256SUMS` | Its checksum |
| `pyi_list.py` | Lists the PyInstaller archive inside a program |
| `pyc_dis.py` | Disassembles a `.pyc`, every function included |
| `solution/` | Answers, the original source and build script, an extractor, and a PIN finder |
