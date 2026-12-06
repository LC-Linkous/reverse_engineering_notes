# Crackme with Ghidra

Three small "lab locker" programs ask for a password or a key. Each one hides
it a little better. Open them in Ghidra, find out how each check works, get
in without guessing, and then patch one so any password works.

| | |
| --- | --- |
| **Topic** | Code Analysis → Static Analysis ([README](../../README.md#code-analysis)) |
| **Gear** | None; the programs are included for Windows and Linux |
| **Software** | [Ghidra](https://github.com/NationalSecurityAgency/ghidra/releases), a Java JDK, a terminal |
| **Time** | 1–2 hours for all three levels |

> **Scope.** These programs were written for this exercise, and you're free
> to take them apart. Reverse engineering someone else's software can be
> restricted by its license or by law; see the main README's notes before
> trying these techniques elsewhere.

> **Spoilers.** [`solution/`](solution/) has the source code, the answers, and a
> walkthrough. Leave it closed until you've tried.

## What you will learn

- How to load a program into Ghidra and find where it checks your input
- Why `strings` is always the first thing to try, and how a program can defeat it
- How to read decompiled code, and how renaming and retyping make it readable
- How compilers rewrite simple math (multiplying by 7, `% 10000`) into
  instructions that don't look like the source
- How to patch a branch, and why the obvious patch can backfire

## What you need

### Hardware

- A 64-bit computer running Windows 10 or newer, Linux, or macOS, with at
  least 4 GB of RAM. Ghidra runs on all three; the programs themselves run on
  Windows and Linux (see [Running on macOS](#running-on-macos)).

### Software

| What | Version | Get it |
| --- | --- | --- |
| Ghidra | 12.1 (11.x also works) | [Ghidra releases](https://github.com/NationalSecurityAgency/ghidra/releases): download the `.zip` under **Assets** |
| Java JDK | 21, 64-bit, for Ghidra 12.1 | [Adoptium Temurin](https://adoptium.net/temurin/releases/). It must be the full JDK, not just a runtime. Newer Ghidra releases may need a newer JDK; check the `GettingStarted` file in the Ghidra download. |
| A hex editor (optional) | Any | For the patching step without Ghidra: [HxD](https://mh-nexus.de/en/hxd/) on Windows, or `xxd` / `hexedit` on Linux |

### Before you start

- You'll be reading C-like code. You don't need to write C, but you should
  know what an `if` statement, a loop, and a function call look like.
- The [unknown-protocol-pcap](../unknown-protocol-pcap/) demo is good practice
  for reading hex, which helps with level 2.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/crackme-ghidra
```

The programs are in `bin/windows/` (`level1.exe`, `level2.exe`, `level3.exe`)
and `bin/linux/` (`level1`, `level2`, `level3`). Use the folder that matches
your computer.

### 2. Check the programs and run one

Make sure the files are the ones published here. Compare the output with
[`SHA256SUMS`](SHA256SUMS):

```
Get-FileHash bin\windows\level1.exe        # Windows PowerShell
sha256sum bin/linux/level1                 # Linux
```

Then run level 1 and enter any wrong password:

```
bin\windows\level1.exe                     # Windows
chmod +x bin/linux/level*                  # Linux, once (a ZIP download drops the execute bit)
./bin/linux/level1                         # Linux
```

Expected:

```
Lab locker, level 1
Password: hello
Access denied.
```

**On Windows**, SmartScreen may say "Windows protected your PC" because the
programs aren't signed. Click **More info → Run anyway**. Some antivirus
tools also flag small unsigned programs like these; if the checksum matches
`SHA256SUMS`, it's the file from this repository.

### 3. Install Ghidra

1. Install the JDK and make sure `java -version` works in a new terminal.
2. Unzip the Ghidra download anywhere you like; there's no installer.
3. Start it with `ghidraRun.bat` (Windows) or `./ghidraRun` (Linux/macOS)
   from the unzipped folder. The first start can take a minute.
4. Create a project: **File → New Project → Non-Shared Project**, pick a
   folder, and name it `crackme`.

### 4. Import and analyze a level

1. **File → Import File**, and pick `level1` (or `level1.exe`). Accept the
   detected format.
2. Double-click the imported file to open it in the CodeBrowser.
3. When Ghidra asks to analyze, click **Yes**, then **Analyze** with the
   default options.

Repeat for each level when you get to it.

### 5. Solve the three levels

Work through the questions in [What to look for](#what-to-look-for). Each
level is done when the program prints `Access granted.` for something you
worked out rather than guessed.

Useful Ghidra windows:

| Window | How to open it | Use it for |
| --- | --- | --- |
| Defined Strings | **Window → Defined Strings** | Text stored in the program; double-click to jump to it |
| Symbol Tree | Left side of the CodeBrowser | Function names, when the program still has them |
| Decompiler | Right side; click any function | C-like view of the code |
| References | Right-click a string or function → **References → Show References to** | Finding where something is used |

In the decompiler, press **L** on a variable or function to rename it, and
**Ctrl+L** to change its type. Both make the code easier to read.

### 6. Patch level 1

Change level 1 so it lets you in without the password:

1. In `main`, find the `if` that decides between `Access granted.` and
   `Access denied.`, and click on it in the decompiler. The Listing on the
   left jumps to the matching instructions: a `TEST`, then a conditional jump
   (`JZ`).
2. Right-click the `JZ` instruction → **Patch Instruction**, change it, and
   press Enter.
3. Save the patched program: **File → Export Program**, choose the
   **Original File** format, and give it a new name such as
   `level1_patched.exe`.
4. Run the patched copy and try a wrong password, then the right one.

The result may surprise you. Question 7 is about why.

## What to look for

**Level 1**

1. Before opening Ghidra, run `strings` on the program (on Windows, use
   Ghidra's Defined Strings window, or `strings` from
   [Sysinternals](https://learn.microsoft.com/sysinternals/downloads/strings)).
   Which string looks like a password?
2. In Ghidra, find `check_password`. What does it compare your input against,
   and which library function does the comparing?

**Level 2**

3. `strings` doesn't find a password this time. Read `check_password`. What
   does it check before the loop, and what happens to each character inside it?
4. The loop compares against bytes stored in the program. Find them (double-click
   the name in the decompiler) and decode them to recover the password.

**Level 3**

5. This program has no function names. Starting from the `Key (NNNN-NNNN):`
   string, find the function that checks the key, and rename the functions and
   variables as you work out what they do.
6. Write the rule for a valid key as a formula, using A for the first group of
   four digits and B for the second. Then make your own key.

**Patching**

7. After the patch in step 6, does the right password still work? Why? What
   patch would let *any* password through?

<details>
<summary>Hints</summary>

- 2: Look at the function that `check_password` calls.
- 3: `^` is XOR. If `x ^ k == y`, then `x == y ^ k`.
- 4: The stored bytes are 14 long, the same as the length check.
- 5: Look for references to the prompt string, then follow the call right after
  the input is read.
- 6: In the disassembly, multiplying by 7 shows up as a shift and a subtract,
  and `% 10000` shows up as a multiply by a large constant. The decompiler
  usually turns both back into ordinary math; trust it, but check it.
- 7: Turning `JZ` into `JNZ` doesn't remove the check; it reverses it. Look
  at what `NOP` does to an instruction.

</details>

**Stretch goals**

- Write a key generator for level 3 that prints a different valid key each run.
- Patch level 3 instead of solving it.
- Run a level in a debugger (x64dbg on Windows, `gdb` on Linux), stop inside
  the check, and watch the comparison happen.

## Running on macOS

Ghidra runs on macOS, and you can do every step except running the programs.
To run them, use a Windows or Linux virtual machine, or rebuild them from
[`solution/src/`](solution/src/) with `cc` (spoilers: that's the source code).

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Ghidra says it can't find a supported JDK | A JDK isn't installed, it's the wrong version, or only a runtime (JRE) is installed. Install the full JDK and open a new terminal. |
| `Permission denied` running a Linux program | Run `chmod +x bin/linux/level*` |
| Windows blocks or deletes an `.exe` | SmartScreen or antivirus; see step 2. Check the file against `SHA256SUMS`. |
| The decompiler shows `undefined4` and `param_1` everywhere | Normal for level 3. Rename (**L**) and retype (**Ctrl+L**) as you go. |
| The exported program is unchanged | Export with the **Original File** format, not as a Ghidra project file |

## Files

| File | Purpose |
| --- | --- |
| `bin/windows/level1.exe` … `level3.exe` | The programs for Windows (64-bit) |
| `bin/linux/level1` … `level3` | The programs for Linux (64-bit) |
| `SHA256SUMS` | Checksums for every program |
| `solution/` | Spoilers: source code, walkthrough, key generator, build script |
