# Firmware Carving

A flash dump from a (made-up) network camera, the BenchCam BC-200. Work out
what's inside it, extract the pieces, and go through the filesystem the way
you would a real device's firmware.

| | |
| --- | --- |
| **Topic** | Code Analysis → Firmware; Hardware Analysis → Firmware ([README](../../README.md#firmware)) |
| **Gear** | None; the image is included |
| **Software** | Python 3, and optionally [binwalk](https://github.com/ReFirmLabs/binwalk) |
| **Time** | 1–2 hours |

> **Scope.** The camera, its company, and every password, key, and address in
> this image are made up. Real firmware is usually downloadable from a
> vendor's support site, and reading it is common practice; what you do with
> what you find (for example, logging in to devices you don't own) is where
> the legal limits are.

> **Spoilers.** [`solution/`](solution/) has the full layout, answers, and the
> script that builds the image. Leave it closed until you've tried.

## What you will learn

- How to triage an unknown binary with `file`, `strings`, a hex view, and entropy
- How signature scanning finds formats inside a larger file, and why it reports false matches
- What an embedded Linux image is made of: bootloader data, a device tree, a
  kernel, a root filesystem, and settings storage
- Why entropy can't tell compressed data from encrypted data by itself
- What to look for in an extracted filesystem: accounts, passwords, keys, and
  services left running

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| `PySquashfsImage` | 0.9 or newer | Installed in step 2 from `requirements.txt`; lets `carve.py` unpack the filesystem on any OS |
| binwalk (optional) | 2.3 or 3.x | Linux: `sudo apt install binwalk`. Windows: inside [WSL](https://learn.microsoft.com/windows/wsl/install) (`wsl --install`, then the same `apt` command). macOS: `brew install binwalk`. |
| OpenSSL (optional) | Any | For the password-hash stretch goal. Included with Linux and macOS, and with [Git for Windows](https://git-scm.com/download/win) (run it from Git Bash). |

Every step works with the included `carve.py` alone. binwalk is the tool
you'd use on real firmware, so try it too if you can; the commands for both
are given side by side.

### Before you start

- You should be comfortable reading a hex dump. The
  [unknown-protocol-pcap](../unknown-protocol-pcap/) demo is good practice.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/firmware-carving
```

### 2. Install the Python dependency

```
pip install -r requirements.txt
```

Check it worked:

```
python carve.py scan benchcam-bc200-v1.4.2.bin
```

You should see a short table of offsets and formats, starting with a device
tree at `0x001000`.

### 3. Triage without extracting anything

Look at the file from the outside first:

| Look at | carve.py | Other tools |
| --- | --- | --- |
| What type is it? | — | `file benchcam-bc200-v1.4.2.bin` (Linux, macOS, WSL, Git Bash) |
| Readable text | `python carve.py strings benchcam-bc200-v1.4.2.bin` | `strings -t x benchcam-bc200-v1.4.2.bin` |
| The first bytes | `python carve.py hex benchcam-bc200-v1.4.2.bin --offset 0 --length 0xA0` | `xxd -l 160 benchcam-bc200-v1.4.2.bin` |
| Entropy | `python carve.py entropy benchcam-bc200-v1.4.2.bin` | `binwalk -E benchcam-bc200-v1.4.2.bin` |

Questions 1–4 below go with this step.

### 4. Scan for known formats

```
python carve.py scan benchcam-bc200-v1.4.2.bin
binwalk benchcam-bc200-v1.4.2.bin
```

Compare the two lists. Questions 5–6 go with this step.

### 5. Extract

```
python carve.py extract benchcam-bc200-v1.4.2.bin -o extracted
binwalk -e benchcam-bc200-v1.4.2.bin
```

`carve.py` writes each part to `extracted/`, named by its offset, and unpacks
the filesystem into `extracted/020000_squashfs-root/`. binwalk writes to a
folder whose name depends on its version (`_benchcam-bc200-v1.4.2.bin.extracted/`
for 2.x, `extractions/` for 3.x).

### 6. Go through what you extracted

```
python carve.py dtb extracted/001000_dtb.dtb               # the device tree, as text
python carve.py strings extracted/002000_uimage-payload.decompressed
```

Then open the files under `extracted/020000_squashfs-root/` in any text
editor. Questions 7–10 go with this step.

## What to look for

**Triage (step 3)**

1. What does `file` say the image is? Why can't it do better?
2. Run `strings` on the whole image. What do you learn about the device, and
   what's stored near the end of the image? What *isn't* there that you might
   expect in a Linux device's firmware, and why not?
3. The image starts with a header. Using the hex view, work out its layout:
   the magic bytes, a count, three text fields, a size, and a table. Each
   table entry is 20 bytes. What are the fields, and are the numbers big- or
   little-endian?
4. Read the entropy output. Mark where the image is empty (erased flash is
   `0xFF`), where there's text or structured data, and where it looks random.

**Scanning (step 4)**

5. Match the scan results to the header's table. Which parts have a
   recognized format, and which two don't?
6. binwalk reports some `Zlib compressed data` that `carve.py` doesn't.
   Where are they, and why are they false matches? (Think about what a
   2-byte magic number does in a block of random-looking bytes.)

**Contents (steps 5–6)**

7. From the device tree: what's the serial console's baud rate, how much RAM
   does the device have, and which flash partition is the root filesystem?
8. From the decompressed kernel: what Linux version and compiler built it?
9. In the filesystem, find:
   - the user accounts, and what kind of password hash `etc/shadow` uses
   - a password and an API key stored in plain text
   - a private key
   - a service the startup script runs that shouldn't ship
10. The `update` part is high-entropy like the compressed parts, but nothing
    can decompress it. Compressed or encrypted? What's the evidence? What
    about the `config` part: what's in it?

<details>
<summary>Hints</summary>

- 1: `file` only looks for known magic numbers, mostly at the start of a file.
- 2: Compressed data doesn't contain readable strings. Text inside the kernel
  or filesystem only shows up after extracting.
- 3: The table entries start with a name like `dtb`. A field that reads
  `00 10 00 00` and should be 0x1000 tells you the byte order.
- 6: Each of those offsets is inside a region that another result already
  covers.
- 7: `mtdblock0` is the first partition in the device tree's `partitions` node.
- 9: A hash starting with `$6$` is SHA-512 crypt. Look in `etc/init.d/`.
- 10: Compressed formats start with a header that describes the data. Look at
  the first bytes of `update` with `carve.py hex`.

</details>

**Stretch goals**

- Check whether the `admin` password in `etc/shadow` is the same as the one
  in `etc/benchcam/device.conf`, without cracking anything: hash the plain-text
  password with the same salt (the part between the second and third `$`) and compare.
  `openssl passwd -6 -salt <salt> <password>` does it.
- Verify one partition's CRC32 from the header table (Python's `zlib.crc32`).
- Write a short report: what you'd tell the vendor, ranked by severity.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `carve.py extract` says to install PySquashfsImage | Run `pip install -r requirements.txt` |
| binwalk 2.x refuses to extract as root | Run it as your normal user, or add `--run-as=root` |
| binwalk extracts nothing on Windows | Run it inside WSL; native Windows support is limited |
| `binwalk -E` opens a window or fails without a display | Add `--nplot` for text output (binwalk 2.x) |

## Files

| File | Purpose |
| --- | --- |
| `benchcam-bc200-v1.4.2.bin` | The 512 KiB flash image to analyze |
| `carve.py` | Cross-platform triage tool: scan, entropy, strings, hex, extract, dtb |
| `requirements.txt` | Python dependency (`PySquashfsImage`) |
| `solution/` | Spoilers: layout, answers, and the script that builds the image |
