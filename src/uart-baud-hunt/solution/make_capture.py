"""
Generate the UART capture for this demo: the (made-up) ExampleCam200's
serial console during a boot, recorded by a logic analyzer clipped to the
board's unlabeled debug header.

Two channels, named D0 and D1 like a logic analyzer would:
  D0  the camera's TX (what the camera prints)
  D1  the camera's RX (what the person at the console types)

Someone presses a key during U-Boot's autoboot countdown, gets the U-Boot
prompt, prints the environment, and lets it boot. The serial settings
(115200 baud, 8 data bits, no parity, 1 stop bit) are what students work out.

Writes ../boot-uart.sr (opens in PulseView) and ../boot-uart.vcd.

    python make_capture.py
    python make_capture.py --baud 57600     # a variant with another rate
"""

import argparse
import io
import os
import zipfile

SAMPLE_RATE = 1_000_000

UBOOT_1 = """\r
U-Boot SPL 2021.01-examplecam (Oct 14 2025 - 09:10:02 +0000)\r
DRAM: 64 MiB\r
Trying to boot from SPI\r
\r
\r
U-Boot 2021.01-examplecam (Oct 14 2025 - 09:10:02 +0000)\r
\r
CPU:   ExampleCam EC2 SoC (ARMv7, 600 MHz)\r
Model: ExampleCam200\r
DRAM:  64 MiB\r
SF: Detected w25q40cl with page size 256 Bytes, erase size 4 KiB, total 512 KiB\r
In:    serial@1c28000\r
Out:   serial@1c28000\r
Err:   serial@1c28000\r
Net:   eth0: ethernet@1c30000\r
Hit any key to stop autoboot:  3 \x08\x08\x08 2 """

UBOOT_2 = """\x08\x08\x08 0 \r
=> """

PRINTENV = """printenv\r
arch=arm\r
baudrate=115200\r
board=ec200\r
bootargs=console=ttyS0,115200 root=/dev/mtdblock3 rootfstype=squashfs ro mtdparts=spi0.0:4k(header),4k(dtb),120k(kernel),256k(rootfs),8k(splash),56k(update),64k(config)\r
bootcmd=sf probe 0; sf read 0x81000000 0x1000 0x1000; sf read 0x82000000 0x2000 0x1e000; bootm 0x82000000 - 0x81000000\r
bootdelay=3\r
ethaddr=02:00:5e:10:04:17\r
serial#=EC2-78578\r
stderr=serial@1c28000\r
stdin=serial@1c28000\r
stdout=serial@1c28000\r
ver=U-Boot 2021.01-examplecam (Oct 14 2025 - 09:10:02 +0000)\r
\r
Environment size: 612/8188 bytes\r
=> """

BOOT = """boot\r
SF: Detected w25q40cl with page size 256 Bytes, erase size 4 KiB, total 512 KiB\r
device 0 offset 0x1000, size 0x1000\r
SF: 4096 bytes @ 0x1000 Read: OK\r
device 0 offset 0x2000, size 0x1e000\r
SF: 122880 bytes @ 0x2000 Read: OK\r
## Booting kernel from Legacy Image at 82000000 ...\r
   Image Name:   ExampleCam200 kernel\r
   Image Type:   ARM Linux Kernel Image (gzip compressed)\r
   Data Size:    45314 Bytes = 44.3 KiB\r
   Load Address: 80008000\r
   Entry Point:  80008000\r
   Verifying Checksum ... OK\r
## Flattened Device Tree blob at 81000000\r
   Booting using the fdt blob at 0x81000000\r
   Uncompressing Kernel Image\r
   Loading Device Tree to 83ffa000, end 83ffffff ... OK\r
\r
Starting kernel ...\r
\r
[    0.000000] Booting Linux on physical CPU 0x0\r
[    0.000000] Linux version 4.19.232-examplecam (builder@ec-build) (gcc version 9.3.0 (Buildroot 2021.02)) #1 PREEMPT Tue Oct 14 09:12:44 UTC 2025\r
[    0.000000] CPU: ARMv7 Processor [410fc075] revision 5 (ARMv7), cr=10c5387d\r
[    0.000000] OF: fdt: Machine model: ExampleCam200\r
[    0.000000] Memory: 59812K/65536K available\r
[    0.000000] Kernel command line: console=ttyS0,115200 root=/dev/mtdblock3 rootfstype=squashfs ro mtdparts=spi0.0:4k(header),4k(dtb),120k(kernel),256k(rootfs),8k(splash),56k(update),64k(config)\r
[    0.412881] spi-nor spi0.0: w25q40cl (512 Kbytes)\r
[    0.413310] 7 fixed-partitions partitions found on MTD device spi0.0\r
[    0.413904] Creating 7 MTD partitions on "spi0.0":\r
[    0.414420] 0x000000000000-0x000000001000 : "header"\r
[    0.415112] 0x000000001000-0x000000002000 : "dtb"\r
[    0.415790] 0x000000002000-0x000000020000 : "kernel"\r
[    0.416471] 0x000000020000-0x000000060000 : "rootfs"\r
[    0.417160] 0x000000060000-0x000000062000 : "splash"\r
[    0.417832] 0x000000062000-0x000000070000 : "update"\r
[    0.418509] 0x000000070000-0x000000080000 : "config"\r
[    0.582044] VFS: Mounted root (squashfs filesystem) readonly on device 31:3.\r
[    0.590117] Freeing unused kernel memory: 1024K\r
[    0.601553] Run /sbin/init as init process\r
Starting examplecamd: OK\r
Starting httpd on :80: OK\r
Starting telnetd on :2323 (factory debug): OK\r
\r
ExampleCam200 firmware 1.4.2 (build 2025-10-14)\r
ec200 login: """


class Line:
    """Samples for one UART line, idle high."""

    def __init__(self):
        self.samples = bytearray()
        self.frac = 0.0

    def hold(self, level, seconds):
        exact = seconds * SAMPLE_RATE + self.frac
        n = int(exact)
        self.frac = exact - n
        self.samples.extend(bytes([level]) * n)

    def idle(self, seconds):
        self.hold(1, seconds)

    def send(self, text, baud, gap_bits=0.0):
        bit = 1 / baud
        for ch in text.encode("latin-1"):
            self.hold(0, bit)                       # start bit
            for i in range(8):                      # data, LSB first
                self.hold((ch >> i) & 1, bit)
            self.hold(1, bit * (1 + gap_bits))      # stop bit (plus any idle gap)

    def pad_to(self, n):
        if len(self.samples) < n:
            self.samples.extend(b"\x01" * (n - len(self.samples)))


def build(baud):
    tx, rx = Line(), Line()

    def sync():
        n = max(len(tx.samples), len(rx.samples))
        tx.pad_to(n)
        rx.pad_to(n)

    tx.idle(0.05)
    rx.idle(0.05)
    tx.send(UBOOT_1[:UBOOT_1.index("U-Boot 2021")], baud)   # SPL
    tx.idle(0.18)
    tx.send(UBOOT_1[UBOOT_1.index("U-Boot 2021"):], baud, gap_bits=0.3)
    sync()
    # one second for the "3", then the key press partway into "2"
    tx.idle(0.62)
    sync()
    rx.send("x", baud)
    sync()
    tx.idle(0.0004)
    tx.send(UBOOT_2, baud)
    sync()

    def typed(cmd, then_reply):
        for i, ch in enumerate(cmd):
            tx.idle(0.17 + 0.04 * (i % 3))
            sync()
            rx.send(ch, baud)
            sync()
            tx.idle(0.00005)
            tx.send(ch if ch != "\r" else "", baud)   # echo
            sync()
        tx.send(then_reply, baud, gap_bits=0.2)
        sync()

    tx.idle(1.1)
    sync()
    typed("printenv\r", PRINTENV[len("printenv\r"):])
    tx.idle(2.4)
    sync()
    boot_cmd, rest = BOOT[:len("boot\r")], BOOT[len("boot\r"):]
    # The kernel's first message comes after the kernel is read and unpacked.
    split = rest.index("[    0.000000] Booting Linux")
    typed(boot_cmd, rest[:rest.index("Starting kernel ...")])
    tx.idle(0.05)
    tx.send(rest[rest.index("Starting kernel ..."):split], baud)
    tx.idle(0.03)
    tx.send(rest[split:rest.index("[    0.412881]")], baud, gap_bits=0.1)
    tx.idle(0.35)
    tx.send(rest[rest.index("[    0.412881]"):rest.index("[    0.582044]")], baud, gap_bits=0.1)
    tx.idle(0.15)
    tx.send(rest[rest.index("[    0.582044]"):rest.index("Starting examplecamd")], baud)
    tx.idle(0.4)
    tx.send(rest[rest.index("Starting examplecamd"):], baud, gap_bits=0.5)
    tx.idle(0.3)
    sync()
    return bytes(t | (r << 1) for t, r in zip(tx.samples, rx.samples))


def write_sr(path, raw):
    meta = ("[global]\nsigrok version=0.5.2\n\n[device 1]\ncapturefile=logic-1\ntotal probes=2\n"
            f"samplerate={SAMPLE_RATE // 1_000_000} MHz\ntotal analog=0\nprobe1=D0\nprobe2=D1\nunitsize=1\n")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version", "2")
        z.writestr("metadata", meta)
        z.writestr("logic-1-1", raw)


def write_vcd(path, raw):
    ns = 1_000_000_000 // SAMPLE_RATE
    out = io.StringIO()
    out.write("$date 2026-11-20 $end\n$version make_capture.py $end\n$timescale 1 ns $end\n"
              "$scope module logic $end\n$var wire 1 ! D0 $end\n$var wire 1 \" D1 $end\n$upscope $end\n$enddefinitions $end\n")
    prev = None
    for i, b in enumerate(raw):
        if b != prev:
            out.write(f"#{i * ns}\n")
            if prev is None or (b ^ prev) & 1:
                out.write(f"{b & 1}!\n")
            if prev is None or (b ^ prev) & 2:
                out.write(f"{(b >> 1) & 1}\"\n")
            prev = b
    out.write(f"#{len(raw) * ns}\n")
    with open(path, "w", newline="\n") as f:
        f.write(out.getvalue())


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Generate the UART boot capture.")
    ap.add_argument("--baud", type=int, default=115200, help="Baud rate. Default: 115200.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "boot-uart"))
    a = ap.parse_args()
    raw = build(a.baud)
    write_sr(a.output + ".sr", raw)
    write_vcd(a.output + ".vcd", raw)
    print(f"Wrote {a.output}.sr and .vcd: {len(raw)} samples, {len(raw) / SAMPLE_RATE:.2f} s at "
          f"{SAMPLE_RATE // 1_000_000} MHz, {a.baud} baud")


if __name__ == "__main__":
    main()
