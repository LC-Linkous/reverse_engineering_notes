# File Format Reversing

A (made-up) bench recorder saves instrument readings in its own undocumented
`.bcap` format. You have five capture files and a lab notebook saying what's
in each, but nothing about how the bytes are arranged. Work out the format
by comparing the files, then write a parser that reads any `.bcap` and pulls
out the readings.

| | |
| --- | --- |
| **Topic** | Code Analysis → Software ([README](../../README.md#software)) |
| **Gear** | None; the files are included |
| **Software** | Python 3 (a hex editor is optional; `peek.py` is included) |
| **Time** | 1½–2 hours |

> **Scope.** The format and files are made for this exercise. Reversing a
> file format is normal and legal for interoperability; as always, keep to
> files and software you're allowed to analyze.

> **Spoilers.** [`solution/`](solution/) has the full layout
> ([SPEC.md](solution/SPEC.md)), a complete parser, and the generator that
> made the files. Leave it closed until you've tried.

## What you will learn

- How to approach an unknown binary format: structure first, meaning second
- How comparing files with known, controlled differences reveals each field
- Endianness, fixed headers, tables, and fixed-size records
- How integers, floats, fixed strings, and timestamps look in raw bytes
- How to spot and verify a checksum
- How to turn all of that into a parser, and how to tell when you're right

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux).

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| matplotlib (optional) | Any | `pip install -r requirements.txt`, only for the plot at the end |
| A hex editor (optional) | — | `peek.py` dumps hex without one; see [LAB_SETUP](../../docs/LAB_SETUP.md#hex-editor) for GUI options |

### Before you start

- [unknown-protocol-pcap](../unknown-protocol-pcap/) reverses an unknown
  *protocol* by the same compare-and-deduce method; this does it for a
  *file*. [firmware-carving](../firmware-carving/) is good practice at
  reading raw bytes. Neither is required.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/file-format-reversing
```

### 2. Read the notebook, size up the files

Read `notes.txt`: it says what each file contains. Note each file's size.
Questions 1–2 go with this step.

### 3. Dump the first file

```
python peek.py samples/capture_01.bcap --length 80
```

Look for text you recognize, and for where the readable part ends and the
numbers begin. Questions 3–5 go with this step.

### 4. Compare files

This is the main technique. Diff two files whose differences you know from
`notes.txt`:

```
python peek.py samples/capture_01.bcap samples/capture_02.bcap --diff
python peek.py samples/capture_01.bcap samples/capture_03.bcap --diff
```

Each changed byte lines up with something that changed in the notes. Build
the header field by field. Questions 6–9 go with this step.

### 5. Find the readings

After the header comes a description of the channels, then the readings
themselves. Work out where each starts, how big a reading is, and how to
turn it into a real value (the notes give you the volts and amps to check
against). Questions 10–12 go with this step.

### 6. Check the last four bytes

Every file ends with four bytes that aren't readings. One file in the set is
flagged as maybe corrupted. Questions 13–14 go with this step.

### 7. Write a parser

Put it together: a script that reads a `.bcap` and prints the device, rate,
channels, and readings. Test it on all five files, and check the values
against `notes.txt`. Question 15 goes with this step.

## Questions

**Sizing up**

1. List the file sizes. The files have different numbers of channels and
   samples (from `notes.txt`). Can you already guess how a sample is stored,
   from how the size changes? (Come back and confirm after step 5.)
2. Which files share a device, a rate, or a channel count? Those shared
   traits make good "hold everything else still" comparisons.

**First dump**

3. What are the first four bytes? What are magic bytes for?
4. Which parts of the header are text, and which are numbers? Where's the
   device name?
5. The numbers are little-endian. How can you tell, and what does that mean
   for reading a 4-byte integer by hand?

**Comparing**

6. `capture_01` has 2 channels, `capture_02` has 3. Which byte(s) changed?
   That's the channel count.
7. `capture_01` has 50 samples, `capture_02` has 120. Which field is the
   sample count?
8. `capture_03` uses a different device and rate. Find the sample-rate field
   and the device-name field. How long is the device-name field, and how is
   a short name padded?
9. `notes.txt` says some captures are "calibrated" or have "event marking"
   and some don't. Find the field that encodes those as on/off bits. What
   are the bit values?

**The readings**

10. After the header there's one entry per channel. What's in each entry?
    (Look at `capture_02`, which adds a `TEMP` channel in different units.)
11. Each channel entry has a 4-byte value that isn't text or a small
    integer. The notes say `CH1` on `capture_01` reads about 1.65 V. Using
    that, what is that 4-byte value, and how does it turn a stored reading
    into volts?
12. Where do the readings start, how many bytes is one reading, and in what
    order are the channels stored? Decode the first reading of `capture_01`
    and check it against the notes (about 1.65 V on CH1).

**The footer**

13. How many bytes are left after the last reading? What might four bytes at
    the very end be?
14. `capture_05` is flagged as maybe corrupted. Is it? How can you tell
    using only the file itself?

**Putting it together**

15. Write a parser and run it on all five files. Do the devices, rates,
    channel names, units, and readings match `notes.txt`? Does your CRC check
    pass on four files and fail on `capture_05`?

<details>
<summary>Hints</summary>

- 1: size = header + (per-channel table) + (readings) + footer. Two
  unknowns (header size, reading size) and several files: solve it like
  simultaneous equations.
- 5: A small number like 1000 shows as `e8 03 00 00`, low byte first.
- 9: One or two files differ from the baseline in a single small field near
  the start; compare the bit patterns.
- 11: It's a 32-bit float. `struct.unpack('<f', bytes)` in Python, or
  CyberChef's "Parse float". A reading of 1650 that means 1.65 V implies a
  scale of 0.001.
- 13: Four bytes that change completely between otherwise-similar files, and
  depend on the whole file, suggest a checksum. Try CRC-32 (`zlib.crc32`).

</details>

**Stretch goals**

- Add a `--csv` export to your parser and open a capture in a spreadsheet.
- Plot a channel: `python solution/parse_bcap.py samples/capture_01.bcap --plot ch1.png`
  (needs matplotlib), or your own.
- Write a *writer*: produce a valid `.bcap` (correct CRC) your parser can
  read back. Compare with `solution/make_samples.py`.
- Change one byte of a channel's scale in a hex editor and watch the readings
  and the CRC change.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Readings look like huge or tiny numbers | You haven't applied the per-channel scale, or you read the sample as the wrong type (it's signed 16-bit) |
| Values are off by a factor of 256 or wildly wrong | Endianness or field size is wrong; little-endian, and samples are 2 bytes |
| The float scale reads as nonsense | Read it as `<f` (little-endian float32), not as an integer |
| Your CRC never matches | Compute it over the file *excluding* the last 4 bytes; use CRC-32 (zlib) |
| `peek.py` output is cut off | Pipe it into `more`, or use `--offset`/`--length` to look at one region |

## Files

| File | Purpose |
| --- | --- |
| `samples/*.bcap` | Five capture files to reverse |
| `notes.txt` | The lab notebook: what each file contains |
| `peek.py` | Hex-dump a file, or diff two files (no hex editor needed) |
| `requirements.txt` | matplotlib, only for the optional plot |
| `solution/` | The format spec, a full parser, and the sample generator |
