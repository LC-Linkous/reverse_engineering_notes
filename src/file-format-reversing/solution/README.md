# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `SPEC.md` | The full reconstructed layout of the `.bcap` format |
| `parse_bcap.py` | A complete reader: prints the header and readings, checks the CRC, exports CSV, plots |
| `make_samples.py` | Generates `../samples/*.bcap` and `../notes.txt` (the only full "documentation" of the format) |

Regenerate the samples with `python solution/make_samples.py` (deterministic).

## Answers

The full layout is in [SPEC.md](SPEC.md). In short: a 48-byte header, a
12-byte entry per channel, then `sample_count` rows of `channel_count`
signed 16-bit readings, then a 4-byte CRC-32. Everything is little-endian.

1. Sizes: 276, 808, 464, 864, 276 bytes. Compare two files that differ only
   in sample count: `capture_01` (2 ch, 50 samples, 276 B) vs a 120-sample
   version. Each extra sample adds `2 × channels` bytes, so a reading is a
   2-byte value per channel. (Full check in question 15.)
2. `capture_01`, `02`, `05` are device BL-204; `03`, `04` are BL-915-X.
   `01`, `02`, `05` are 1 kHz. `03` and `04` have one channel. Those shared
   traits are what make the diffs in step 4 clean.
3. `42 43 41 50` = `BCAP`. Magic bytes identify the format and its byte
   order at a glance, so a reader can reject the wrong kind of file early.
4. Text: the magic at the start, and the device name (`BL-204`) at 0x1C.
   Everything else in the header is numeric. The channel names (`CH1`, etc.)
   are text too, further in.
5. A known small value gives it away: the rate 1000 is stored `e8 03 00 00`
   (0x03E8 = 1000) with the low byte first, so it's little-endian. Reading a
   4-byte integer by hand means reversing the bytes: `e8 03 00 00` →
   0x000003E8.
6. The byte at **0x08** (a uint16): `02` vs `03`. Channel count.
7. The field at **0x10** (a uint32): 0x32 = 50 vs 0x78 = 120. Sample count.
8. Sample rate is at **0x0C** (uint32); device name at **0x1C**, **16 bytes**,
   ASCII, padded with `00`. `capture_03` shows both: rate 500 and
   `BL-915-X`.
9. The field at **0x06** (uint16), flags: **bit 0 = calibrated, bit 1 =
   event marking**. `capture_01` = 0x0001 (calibrated), `capture_03` =
   0x0002 (events, not calibrated), `capture_04` = 0x0000 (neither).
10. A 12-byte entry per channel, starting at 0x30: a 6-byte name
    (null-padded), a 2-byte unit code (0 = V, 1 = A, 2 = degC, 3 = raw),
    and a 4-byte number. `capture_02`'s third entry is `TEMP`, unit 2
    (degC).
11. It's a **float32 scale**. `6f 12 83 3a` as `<f` is 0.001. A stored
    reading of 1650 × 0.001 = 1.65 V, matching the notes. So
    value = raw × scale.
12. Readings start right after the channel table (0x30 + 12 × channels).
    One reading is a signed 16-bit value per channel, stored channel 0
    then channel 1 then ... per row. `capture_01`'s first pair is
    `72 06 60 08` = 1650, 2144 → 1.650 V and 2.144 V. CH1 ≈ 1.65 V. ✓
13. After the last reading, 4 bytes remain. A 4-byte value that changes
    completely between near-identical files and depends on all the data is a
    checksum.
14. Yes, `capture_05` is corrupted. Compute CRC-32 (zlib) over the whole
    file except the last 4 bytes and compare with those 4 bytes: they don't
    match (`parse_bcap.py` reports stored 0x577bdece vs calculated
    0xad6929d8). The other four files match.
15. `parse_bcap.py` reads all five. The devices, rates, channel names,
    units, and readings match `notes.txt`: BL-204/BL-915-X, 1 kHz/500 Hz/
    8 kHz, CH1/CH2/TEMP/PROBE in V/A/degC/raw, CH1 ≈ 1.65 V sine,
    TEMP ≈ 24 C, etc. The CRC passes on 01–04 and fails on 05.

## Teaching notes

- The core method is step 4: hold everything constant and change one thing.
  The samples are built so that each field can be isolated by a diff of two
  files whose notebook entries differ in exactly that field.
- Three field types that trip students up: the **float32** scale (they try
  to read it as an int), the **signed** 16-bit samples (unsigned gives huge
  numbers for negative readings), and the **CRC range** (including or
  excluding the 4 CRC bytes themselves).
- The size-equation in question 1 is a good warm-up: with two unknowns
  (header+table size, bytes per sample) and several files, it's solvable
  before touching a single byte.
- Pairs with unknown-protocol-pcap (same method, for a wire protocol).
- Extension: hand students a sixth file built with a *different* version
  number or an extra header field, and ask them to make their parser handle
  both.

## What was tested

| Check | Result |
| --- | --- |
| `make_samples.py` regenerates the five files + notes.txt (deterministic) | Same bytes each run |
| `peek.py` dump and `--diff` | Work; diffs isolate the fields as described |
| `parse_bcap.py` on all five files | Header, channels, and readings match notes.txt |
| CRC check | Passes on 01–04, fails on 05 (one flipped bit) |
| `--csv` and `--plot` | Work (plot needs matplotlib) |
| Windows, macOS | Not run; plain Python with no OS-specific code |
