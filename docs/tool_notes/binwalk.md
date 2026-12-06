# binwalk

Scans a file for embedded file types by their signatures, measures entropy,
and extracts what it finds. The standard first tool for firmware images.

| | |
| --- | --- |
| **Category** | [Firmware Tools](../../README.md#firmware-tools) |
| **Cost** | Free, open source |
| **Platforms** | Linux and macOS; Windows through WSL |
| **Official docs** | [github.com/ReFirmLabs/binwalk](https://github.com/ReFirmLabs/binwalk) |

binwalk 3 is a rewrite (in Rust) of binwalk 2 (Python). The basic commands
below work in both; output formats and extraction folders differ.

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#binwalk).

## First commands

```
binwalk firmware.bin           # list the signatures found, with offsets
binwalk -E firmware.bin        # entropy (binwalk 2: add --nplot for text only)
binwalk -e firmware.bin        # extract what it recognizes
binwalk -Me firmware.bin       # extract, then scan and extract inside the results (2.x)
```

Pair it with:

```
file firmware.bin              # what the whole file looks like
strings -t x firmware.bin      # readable text with hex offsets
xxd -s 0x1000 -l 256 firmware.bin   # hex view at an offset
```

## Reading the results

- **Every hit is a lead, not a fact.** Short magic numbers (2–4 bytes) turn
  up by chance in compressed or encrypted data. A real match usually has a
  sensible size and header, and lines up with the regions in the entropy plot.
- **High entropy with no signature** is compressed data in a format binwalk
  doesn't know, or encrypted data. Entropy alone can't tell which.
- **Flat, zero entropy** is padding: `0xFF` (erased flash) or `0x00`.

## Common problems

| Symptom | Fix |
| --- | --- |
| binwalk 2 won't extract as root | Run as your normal user, or add `--run-as=root` |
| A format is listed but not extracted | binwalk 2 calls outside tools (`unsquashfs`, `sasquatch`, `jefferson`, and others); install the missing one |
| Dozens of tiny "Zlib" or "LZMA" hits | False matches in compressed data; check them against the entropy plot |
| Doesn't run on Windows | Use WSL; the files are under `/mnt/c/` |

## Used in

- [firmware-carving](../../src/firmware-carving/) (which also includes `carve.py`, a small cross-platform tool that does the same basic steps)
