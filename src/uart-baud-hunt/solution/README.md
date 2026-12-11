# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `decode_uart.py` | Estimates the baud rate and decodes a channel (plain Python) |
| `make_capture.py` | Generates `../boot-uart.sr` and `../boot-uart.vcd` (`--baud` for variants) |

## Answers

1. **D0** is the camera's transmit line: long bursts through the whole
   capture. **D1** is its receive line: a few short bursts, each a single
   character. Both idle high.
2. A bit is **8.68 µs**, so **115200 baud**. At 1 MHz, each bit comes out as
   8 or 9 samples, so one bit can't be measured better than ±1 sample (about
   ±12%). A run of several bits spreads that error over all of them, and
   averaging many pulses (as `decode_uart.py` does) lands within a couple of
   percent. UARTs tolerate roughly 2–3% error, so round to the nearest
   standard rate.
3. Garbage characters and many framing errors (the stop bit isn't high
   where the decoder expects it). At 57600, `decode_uart.py` reports about
   1,100 framing errors.
4. U-Boot SPL and U-Boot 2021.01-examplecam, built 2025-10-14; a "ExampleCam
   EC2 SoC" (ARMv7, 600 MHz) with 64 MiB of RAM.
5. A Winbond **W25Q40CL**, 512 KiB, 256-byte pages, 4 KiB erase blocks.
6. An `x` during the countdown, at "2", which stops autoboot and gives the
   `=>` prompt; then `printenv` and `boot`.
7. The environment, including `bootargs=console=ttyS0,115200 root=/dev/mtdblock3
   ... mtdparts=spi0.0:4k(header),4k(dtb),120k(kernel),256k(rootfs),8k(splash),56k(update),64k(config)`,
   the MAC address, and `serial#=EC2-78578`. The partitions:

   | Partition | Offset | Size |
   | --- | --- | --- |
   | header | 0x00000 | 4 KiB |
   | dtb | 0x01000 | 4 KiB |
   | kernel | 0x02000 | 120 KiB |
   | rootfs | 0x20000 | 256 KiB |
   | splash | 0x60000 | 8 KiB |
   | update | 0x62000 | 56 KiB |
   | config | 0x70000 | 64 KiB |

   It matches the firmware-carving image's header table and device tree
   exactly. The console also confirms the baud rate (`console=ttyS0,115200`
   and `baudrate=115200`), once you've decoded it.
8. `sf read 0x81000000 0x1000 0x1000`: the device tree (4 KiB at flash
   0x1000) into RAM at 0x81000000. `sf read 0x82000000 0x2000 0x1e000`: the
   kernel partition (120 KiB at 0x2000) into 0x82000000. Then `bootm` boots
   the kernel at 0x82000000 with that device tree.
9. `examplecamd`, `httpd` on port 80, and `telnetd on :2323 (factory debug)`,
   which is the backdoor from the firmware and the network triage demos. It
   ends at `ec200 login:`, waiting for a login on the serial console.
10. With the prompt, they can change `bootargs` before booting, for example
    adding `init=/bin/sh` to get a root shell with no login, or point
    `bootcmd` somewhere else, or read and write flash with `sf`. A production
    device should set `bootdelay=0` or `-2` (or require a password to
    interrupt), disable the console or the prompt, and use secure boot so a
    changed environment or image won't run.

## Rebuilding and variants

```
python make_capture.py
python make_capture.py --baud 57600 -o variant
```

`--baud` changes everything at once (both lines, the timing), so the log
text still says 115200; edit `PRINTENV` and `BOOT` in the script to match if
you hand out a variant. The log text is in the constants at the top.

## What was tested

Decoded with sigrok-cli 0.7.2 (`-P uart:rx=D0:baudrate=115200`, and `D1`)
and with `decode_uart.py`, at the default rate and at 57600: no framing
errors at the right rate, many at the wrong one. The PulseView GUI steps
haven't been run here.
