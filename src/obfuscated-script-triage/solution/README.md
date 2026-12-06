# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `payload.py` | The clean payload hidden inside `../sample.py` (inert; see its header) |
| `make_sample.py` | Builds `../sample.py` from `payload.py`; its docstring documents every layer |
| `iocs.py` | Pulls IOCs out of decoded text: `python ../peel.py ../sample.py --all \| python iocs.py` |

The sample is regenerated with `python solution/make_sample.py`. It is
deterministic, so the result is byte-for-byte the same each time.

## Answers

1. It claims to be a "benchsvc updater stub - do not edit". Malware labels
   itself as something boring and official so an administrator who glances at
   it moves on, and so the "do not edit" discourages a closer look.
2. About 9 KB, and almost none of it is readable: after two short lines it's
   one enormous base64 blob. A script that's mostly one encoded string is
   obfuscated, which is itself a finding — legitimate code rarely looks like
   this.
3. Reading decodes the bytes as data; nothing in the file gets control.
   Running it hands control to the hidden code, which is exactly what it was
   written to get. "Just to see what it does" is how the sample does what it
   does.
4. `exec(_b.b64decode('...'))`. Watch for, in Python: `exec`, `eval`,
   `compile`, `__import__`, and indirect forms like
   `getattr(__builtins__, 'ex'+'ec')`. PowerShell: `Invoke-Expression`
   (`iex`), `& ([scriptblock]::Create(...))`, `powershell -EncodedCommand`.
   JavaScript: `eval`, `new Function(...)`, `atob` feeding one of those.
5. **Base64.** Decoding it (CyberChef "From Base64", or
   `base64.b64decode(...)` and `print`) gives a second loader.
6. It builds the code as a **list of character codes** and turns it back
   into text at run time, so the words never appear as strings.
7. Each code is **XOR**ed with a one-byte key, `_k = 60` (**0x3C**). The
   loader un-XORs them: `bytes(c ^ _k for c in [...])`.
8. The clean payload: it prints `[benchsvc] training sample ran`, builds a
   command-and-control URL and a `schtasks` persistence string, and writes
   a marker file to the temp folder, then prints its path.
9. No. At the two points where a real sample would act, this one doesn't:
   it never contacts the C2 (the address is a reserved `.invalid` domain
   that can't resolve), and it never runs the persistence command (it's only
   a string). A real version would beacon to the C2 for instructions and run
   the `schtasks` line to relaunch itself at every logon.
10. IOCs:
    - URL / C2: `https://update-cdn.benchsvc.invalid/v1/beacon`
    - file path: `%APPDATA%\benchsvc\upd.py`
    - persistence: `schtasks /create /tn BenchSvcUpdate /tr "%APPDATA%\benchsvc\upd.py" /sc onlogon /f`
    - marker written: `benchsvc_training_marker.txt` in the temp folder
11. It's split and joined:
    `"https://" + "update-cdn" + "." + "benchsvc" + "." + "invalid" + "/v1/beacon"`.
    Splitting a string hides it from a search for the whole URL or domain.
    Reassembled, it's `https://update-cdn.benchsvc.invalid/v1/beacon`.
12. A `grep` over the *original* `sample.py` finds nothing useful: it's all
    base64. Even over the decoded payload, a search for the full URL or the
    domain misses it, because it's split (question 11). `iocs.py` finds the
    path and `schtasks` (those aren't split) but not the URL; you have to
    reassemble that by eye. String searches are a start, not the whole job.
13. A reasonable workflow:
    1. **Don't run it.** Copy it somewhere isolated.
    2. **Classify** the file (type, size, how much is readable).
    3. **Find the sink** (`exec`/`eval`/`iex`/...).
    4. **Decode the source** it runs, as data, one layer at a time.
    5. **Repeat** until you reach cleartext.
    6. **Extract IOCs** and reassemble any that are split.
    7. **Only then**, if you still need behavior (network traffic, files
       touched, registry changes), run it in an isolated, monitored
       sandbox with no real network. Dynamic analysis shows what actually
       happens, including things hidden from static analysis; static
       analysis first tells you whether it's even safe to get that far,
       and what to watch for.

## Teaching notes

- The sample is intentionally inert and heavily commented in its decoded
  form, so students can confirm for themselves that it's safe once peeled.
  The habit being taught is to decode before trusting that.
- The layers are, in order: base64 → (character codes XOR 0x3C) → cleartext,
  with the C2 further hidden by string splitting. That's a realistic but
  mild version of what packers do; real samples nest many more and mix
  languages.
- Good discussion question: at what point would you move to dynamic
  analysis, and what would change if the sample were 500 KB instead of 9 KB,
  or in a language you couldn't read?
- Pairs with dotnet-ilspy and pyinstaller-unpack as the "someone tried to
  hide the code" set.

## What was tested

| Check | Result |
| --- | --- |
| `make_sample.py` regenerates `../sample.py` (deterministic) | Same bytes each run |
| `peel.py` one layer and `--all` | Decodes base64 then the XORed char codes to the clean payload; never calls exec/eval |
| `iocs.py` on the peeled payload | Finds the path and `schtasks`; the split URL is reassembled by hand (question 11) |
| Running the sample in this sandbox (to confirm it's inert) | Prints the banner and writes the temp marker; no network, no persistence |
| Windows, macOS | Not run; the scripts are plain Python with no OS-specific code |
