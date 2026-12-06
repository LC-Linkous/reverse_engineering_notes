# SPI Flash Dump

The (made-up) BenchCam BC-200 keeps its firmware on an 8-pin SPI flash chip.
A logic analyzer was clipped onto the chip with a test clip while the camera
powered up, and it recorded the bootloader reading from it. Identify the
signals, decode the flash commands with the chip's datasheet, and rebuild
the parts of the firmware that crossed the wire, without ever reading the
chip directly.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis / Firmware ([README](../../README.md#signal-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [PulseView / sigrok-cli](https://sigrok.org/wiki/Downloads), Python 3 |
| **Time** | 1–2 hours |

> **Scope.** The capture is generated for this exercise. Clipping onto a
> flash chip on a powered board is how firmware is often recovered from
> devices; do it on hardware you own.

> **Spoilers.** [`solution/`](solution/) has the answers, a rebuild script,
> and the script that makes the capture. Leave it closed until you've tried.

## What you will learn

- How SPI works: chip select, clock, two data lines, and clock modes
- How to identify the four signals on an unlabeled capture
- How to read a flash chip's command set from its datasheet: ID, status, read, fast read
- How to rebuild a memory image from bus traffic, and verify it
- Why sniffing a boot only gets you the parts that were read

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| PulseView and sigrok-cli | PulseView 0.4.2 or a nightly; sigrok-cli 0.7 | [sigrok.org/wiki/Downloads](https://sigrok.org/wiki/Downloads); see [LAB_SETUP](../../docs/LAB_SETUP.md#pulseview) |
| Python | 3.8 or newer | For rebuilding the image; no packages needed |

### Datasheet

The Winbond **W25Q40CL** datasheet: search for W25Q40CL on
[winbond.com](https://www.winbond.com/). Its **Instructions** section lists
every command, and the **Manufacturer and Device Identification** table lists
the ID bytes.

### Before you start

- [uart-baud-hunt](../uart-baud-hunt/) shows this camera's boot log, which
  says which chip it has and what the bootloader reads. It's the best warm-up.
- [firmware-carving](../firmware-carving/) is the full image you'll partly rebuild.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/spi-flash-dump
```

### 2. Identify the signals

Open `boot-spi.sr` in PulseView. There are four channels, **D0–D3**, and about
half a second of activity. Zoom in on the very start, then on a later burst.
Questions 1–2 go with this step.

### 3. Decode the commands

1. **Add protocol decoder** → **SPI**, and assign CS#, CLK, MOSI, and MISO.
   Set the clock mode (CPOL and CPHA) that matches what you saw.
2. Stack the **SPI flash** decoder on top of it. Its chip list is short;
   pick the closest one and see what it says.
3. Read the first few transactions with the datasheet open.

Questions 3–6 go with this step.

### 4. Rebuild the image

Get the bytes out. With sigrok-cli, either of these:

```
sigrok-cli -i boot-spi.sr -P spi:cs=<ch>:clk=<ch>:mosi=<ch>:miso=<ch> -B spi=miso > miso.bin
sigrok-cli -i boot-spi.sr -P spi:cs=<ch>:clk=<ch>:mosi=<ch>:miso=<ch> -A spi=miso-data > miso.txt
```

The first writes every byte the flash sent, all transactions run together;
the second lists them as text. Then write a short Python script that puts
each read's data at its flash address in a 512 KiB file filled with `0xFF`.
Questions 7–9 go with this step.

## What to look for

**The signals (step 2)**

1. Which channel is chip select, which is the clock, and which are the two
   data lines? Which data line is the controller talking and which is the
   flash answering?
2. What's the clock frequency? Does the clock idle low or high, and is data
   sampled on its rising or falling edge? Which SPI mode is that?

**The commands (step 3)**

3. The first three transactions are short. Using the datasheet, what is each
   command, and what did the chip answer?
4. What chip is it, and how big? What does the SPI flash decoder call it,
   and why is that wrong?
5. The next three transactions are reads. What command, address, and
   length is each one? Two use one command and the last uses another. What's
   different about the last one, and what do you have to skip?
6. Compare the addresses and lengths with `bootcmd` and the partition table
   from [uart-baud-hunt](../uart-baud-hunt/). What is each read?

**The image (step 4)**

7. The first read starts with `42 43 46 57`. What is it? Decode its
   partition table (or reuse your notes from firmware-carving).
8. Rebuild the image. Check the header's CRC32 for each partition you have.
   Which partitions can you verify, and which can't you? Why weren't the
   others read during this capture?
9. Run `python ../firmware-carving/carve.py scan rebuilt.bin` on your
   rebuilt image. What's there?

<details>
<summary>Hints</summary>

- 1: CS# goes low before each burst and high after. The clock only toggles
  while CS# is low.
- 2: Zoom in until you see single clock cycles. Mode 0 is idle low, sample on rising.
- 3: Look up `AB`, `9F`, and `05` in the datasheet's instruction table.
- 4: The JEDEC ID is three bytes: manufacturer, memory type, capacity.
  Capacity `13` means 2^19 bytes.
- 5: `0B` is "Fast Read". Check how many bytes come between the address and the data.
- 8: The kernel mounts the root filesystem after the bootloader is done.
- In Python, `bytearray(b"\xff" * 0x80000)` is an erased 512 KiB chip, and
  `zlib.crc32(data)` computes a CRC32.

</details>

**Stretch goals**

- Write the whole rebuild in one script that reads `boot-spi.sr` directly:
  it's a ZIP holding raw samples, one byte per sample, one bit per channel.
- Compare your rebuilt regions with
  `../firmware-carving/benchcam-bc200-v1.4.2.bin`, byte for byte.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| SPI decoder shows nothing or nonsense | Channels assigned wrong, or the wrong clock mode |
| Bytes look shifted by one bit | Wrong CPHA: sampling on the wrong clock edge |
| The kernel's CRC fails | The fast read's dummy byte wasn't skipped, or an address is off |
| sigrok-cli `-B` output is longer than expected | It includes the bytes MISO sent during each command phase (`FF`); split by transaction instead |

## Files

| File | Purpose |
| --- | --- |
| `boot-spi.sr` | The capture: 4 channels, 8 MHz, about 0.5 s |
| `solution/` | Spoilers: answers, `rebuild_flash.py`, and the capture generator |
