# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `src/level1.c`, `level2.c`, `level3.c` | Source for each level |
| `keygen.py` | Key generator for level 3 |
| `build.sh` | Rebuilds every program in `../bin` and refreshes `../SHA256SUMS` |

## Answers

| Level | Answer | How it's hidden |
| --- | --- | --- |
| 1 | Password `ghidra-is-free` | Plain text in the program; `strcmp` against your input |
| 2 | Password `sybil-sees-all` | Stored XOR'd with `0x5A`; checked one character at a time |
| 3 | Any `NNNN-NNNN` with A ≥ 1000 and B = (A × 7 + 1337) mod 10000, for example `4821-5084` | No stored key at all, and the program is stripped |

## Walkthrough

### Level 1

`strings` shows `ghidra-is-free` next to the prompts. In Ghidra,
`check_password` is in the Symbol Tree; the decompiler shows it returning
whether `strcmp(input, "ghidra-is-free")` is 0. The point is that you
should check `strings` before anything else.

### Level 2

`check_password` first checks that the input is 14 characters long
(`0xE` in the Listing), then loops, comparing `input[i] ^ 0x5A` with byte `i`
of a 14-byte array named `secret`. XOR undoes itself, so each password byte
is `secret[i] ^ 0x5A`:

```
29 23 38 33 36 77 29 3f 3f 29 77 3b 36 36   (secret)
 s  y  b  i  l  -  s  e  e  s  -  a  l  l   (each ^ 0x5A)
```

Ghidra doesn't decode this for you; students can do it in Python, in
CyberChef, or by hand. Worth pointing out: the plaintext never exists in
memory, so even a debugger doesn't show it, only the comparison.

### Level 3

No names, so start from the `Key (NNNN-NNNN):` string, find the code that
uses it (that's `main`), and follow the call made after the input is read.
That function checks:

1. length is 9 and character 4 is `-`
2. each group of four is all digits (a helper converts them, returning -1 on
   a non-digit)
3. the first group is at least 1000. The Listing compares against 999
   (`0x3E7`) and branches if it's less than or equal, so the decompiler may
   show it as `999 < a` or `a < 1000`.
4. the second group equals `(a * 7 + 1337) % 10000`

Two compiler details students run into:

- `a * 7` is compiled as `(a << 3) - a`: shift left 3 (× 8), then subtract `a`.
- `% 10000` is compiled as a multiply by `0x68DB8BAD` and shifts: division by
  a constant, done without a divide instruction. The decompiler usually shows
  `% 10000` again; the disassembly doesn't.

`1337` appears as `0x539`. `python keygen.py` prints a valid key;
`python keygen.py 4821` gives `4821-5084`.

### Patching level 1

After `check_password` returns, `main` runs `TEST EAX,EAX` then `JZ` to the
`Access denied.` branch. The bytes are `85 C0 74 16`, and they appear only
once in each build:

| Build | File offset of `85 C0 74 16` |
| --- | --- |
| `bin/linux/level1` | `0x12C3` |
| `bin/windows/level1.exe` | `0x9B8` |

- **JZ → JNZ** (`74` → `75`, the third byte): reverses the check. Wrong
  passwords get in and the right one is refused. This is question 7's point.
- **NOP the jump** (`74 16` → `90 90`): the branch never happens, so every
  input gets `Access granted.` This is the patch that answers question 7.

Both can be done in Ghidra (Patch Instruction, then Export Program → Original
File) or in a hex editor at the offsets above.

## Rebuilding

```
./build.sh
```

Needs `gcc` and the MinGW-w64 cross compiler
(`sudo apt install gcc gcc-mingw-w64-x86-64` on Debian/Ubuntu). Programs are
built at `-O0` so the code stays close to the source. Levels 1 and 2 keep
their function names but no debug information, and level 3 is fully stripped.
Rebuilding with a different compiler version changes the bytes, so update the
offsets above and commit the new `SHA256SUMS`.

For an assignment variant, change the password in `level1.c` / `level2.c`
(re-encode level 2's bytes with the same XOR key), or the constants in
`level3.c` and `keygen.py`, then rebuild.

## What was tested

The Linux programs were run with correct and incorrect inputs, and the
patches above were applied and run. The Windows programs were checked as
64-bit console programs that depend only on `KERNEL32.dll` and `msvcrt.dll`,
and the Windows patch was checked in the disassembly. They have not yet been
run on Windows or opened in Ghidra; do both once before handing this out.
