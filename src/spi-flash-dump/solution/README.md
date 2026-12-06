# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `rebuild_flash.py` | Decodes the SPI straight from the `.sr`, rebuilds the image, checks the CRC32s (`--compare` checks against the firmware-carving image) |
| `make_capture.py` | Generates `../boot-spi.sr` from `../../firmware-carving/benchcam-bc200-v1.4.2.bin` |

## The transactions

| # | MOSI (controller) | MISO (flash) | Meaning |
| --- | --- | --- | --- |
| 1 | `AB 00 00 00` | `12` | Release from power-down, then the device ID (`12` = W25Q40) |
| 2 | `9F` | `EF 40 13` | JEDEC ID: Winbond (`EF`), SPI NOR (`40`), 2^19 bytes = 512 KiB (`13`) |
| 3 | `05` | `00` | Status register 1: not busy, writes not enabled, no block protection |
| 4 | `03 00 00 00` | 256 bytes | Read 0x000000: the BCFW header page |
| 5 | `03 00 10 00` | 4096 bytes | Read 0x001000: the dtb partition |
| 6 | `0B 00 20 00` + 1 dummy | 122,880 bytes | Fast read 0x002000: the whole 120 KiB kernel partition |

## Answers

1. **D0 = CS#** (low around each burst), **D1 = CLK** (toggles only while
   CS# is low), **D2 = MOSI** (busy at the start of each transaction, then
   zeros), **D3 = MISO** (high during the command, then the data).
2. 2 MHz (500 ns per cycle). The clock idles low, and data is stable on the
   rising edge and changes while the clock is low: **mode 0** (CPOL 0, CPHA 0),
   the default for SPI flash.
3. `AB`: release from deep power-down / read device ID; the chip answers `12`
   after three dummy bytes. `9F`: JEDEC ID, `EF 40 13`. `05`: read status
   register 1, `00`.
4. A Winbond W25Q40CL, 512 KiB (`13` → 2^19 bytes). sigrok's SPI flash
   decoder calls it a W25Q80DV, because that's the only Winbond part in its
   list; the W25Q80DV is 1 MiB (`14`). The ID bytes and the datasheet decide,
   not the decoder's label. U-Boot's log in uart-baud-hunt agrees: w25q40cl, 512 KiB.
5. `03` (READ) at 0x000000 for 256 bytes and 0x001000 for 4096 bytes; then
   `0B` (FAST READ) at 0x002000 for 122,880 bytes. Fast Read has **one dummy
   byte** between the address and the data (it lets the chip run at higher clock
   speeds); skip it.
6. They match `bootcmd`: `sf read ... 0x1000 0x1000` (the device tree) and
   `sf read ... 0x2000 0x1e000` (the kernel). The first read, the header page,
   is U-Boot reading the BCFW header before it boots.
7. `BCFW`: the custom firmware header from firmware-carving, with its
   6-entry partition table and CRC32s.
8. The header CRC, **dtb**, and **kernel** check out. rootfs, splash, update,
   and config weren't read: the bootloader only loads what it needs to start the
   kernel. Linux reads the root filesystem later, and to get it you'd capture
   longer (and much more data), or read the chip directly with a programmer.
9. The device tree at 0x1000 and the U-Boot uImage at 0x2000 (with its gzip
   payload): the same results as scanning the original image, for those regions.

`python rebuild_flash.py --compare ../../firmware-carving/benchcam-bc200-v1.4.2.bin`
shows all three read regions are identical to the original.

## Rebuilding

```
python make_capture.py
```

The capture is generated from the firmware-carving image in this
repository. **If that image is ever rebuilt** (its TLS key changes on every
build), rebuild this capture too, or the CRCs and the comparison won't match.

## What was tested

Decoded with sigrok-cli 0.7.2 (`spi` plus the stacked `spiflash`), and
rebuilt with `rebuild_flash.py`: all three CRC32s match and the regions
are identical to the firmware-carving image. The PulseView GUI steps
haven't been run here.
