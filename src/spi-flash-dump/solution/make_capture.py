"""
Generate the SPI capture for this demo: the (made-up) BenchCam BC-200's
bootloader reading its W25Q40CL SPI flash at power-up, recorded with a
4-channel logic analyzer clipped onto the chip.

The data on the wire is the real content of the firmware-carving image
(../../firmware-carving/benchcam-bc200-v1.4.2.bin), so students can rebuild
those regions byte for byte and check them with the header's CRC32s.

Channels (unlabeled, as a logic analyzer would name them):
  D0  CS#   chip select, active low
  D1  CLK   2 MHz, SPI mode 0 (idles low, data sampled on the rising edge)
  D2  MOSI  controller to flash
  D3  MISO  flash to controller

Transactions, in order (as U-Boot's "sf probe" and "sf read" do):
  AB 00 00 00 -> ID        release from power-down / read electronic ID
  9F -> EF 40 13           JEDEC ID: Winbond, W25Q40
  05 -> 00                 read status register
  03 000000 -> 256 bytes   read the header page
  03 001000 -> 4096 bytes  read the dtb partition
  0B 002000 xx -> 0x1E000  fast read the kernel partition (one dummy byte)

    python make_capture.py        # writes ../boot-spi.sr
"""

import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = os.path.join(HERE, "..", "..", "firmware-carving", "benchcam-bc200-v1.4.2.bin")
OUT = os.path.join(HERE, "..", "boot-spi.sr")

SAMPLE_RATE = 8_000_000   # 4 samples per 2 MHz clock period
HALF = 2                  # samples per clock half-period

CS, CLK, MOSI, MISO = 1, 2, 4, 8


class Bus:
    def __init__(self):
        self.buf = bytearray()
        self.cs, self.mosi, self.miso = CS, 0, MISO   # deselected; MISO pulled up while idle

    def level(self, clk):
        return self.cs | (CLK if clk else 0) | self.mosi | self.miso

    def idle(self, seconds):
        self.buf.extend(bytes([self.level(0)]) * int(seconds * SAMPLE_RATE))

    def select(self):
        self.cs = 0
        self.buf.extend(bytes([self.level(0)]) * 6)

    def deselect(self):
        self.buf.extend(bytes([self.level(0)]) * 4)
        self.cs, self.mosi, self.miso = CS, 0, MISO
        self.buf.extend(bytes([self.level(0)]) * 8)

    def xfer(self, out_byte, in_byte):
        """Clock one byte each way, MSB first. Data changes while CLK is low."""
        low = bytearray()
        for i in range(7, -1, -1):
            self.mosi = MOSI if (out_byte >> i) & 1 else 0
            self.miso = MISO if (in_byte >> i) & 1 else 0
            lo = self.level(0)
            hi = lo | CLK
            low += bytes([lo, lo, hi, hi])
        self.buf += low

    def command(self, mosi_bytes, miso_bytes):
        """One transaction: the controller sends mosi_bytes, then clocks in
        len(miso_bytes) more bytes (sending 0x00) while the flash answers.
        While the controller is sending, the flash's MISO idles high."""
        self.select()
        for b in mosi_bytes:
            self.xfer(b, 0xFF)
        for b in miso_bytes:
            self.xfer(0x00, b)
        self.deselect()


def main():
    image = open(IMAGE, "rb").read()
    bus = Bus()
    bus.idle(0.0005)
    bus.command([0xAB, 0x00, 0x00, 0x00], [0x12])              # device ID of W25Q40
    bus.idle(0.00004)                                           # tRES1: wake-up time
    bus.command([0x9F], [0xEF, 0x40, 0x13])
    bus.idle(0.00002)
    bus.command([0x05], [0x00])
    bus.idle(0.0013)
    bus.command([0x03, 0x00, 0x00, 0x00], image[0x0000:0x0100])     # header page
    bus.idle(0.0021)
    bus.command([0x03, 0x00, 0x10, 0x00], image[0x1000:0x2000])     # dtb partition
    bus.idle(0.0034)
    bus.command([0x0B, 0x00, 0x20, 0x00, 0x00], image[0x2000:0x20000])  # kernel partition, fast read
    bus.idle(0.0008)

    meta = ("[global]\nsigrok version=0.5.2\n\n[device 1]\ncapturefile=logic-1\ntotal probes=4\n"
            f"samplerate={SAMPLE_RATE // 1_000_000} MHz\ntotal analog=0\n"
            "probe1=D0\nprobe2=D1\nprobe3=D2\nprobe4=D3\nunitsize=1\n")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("version", "2")
        z.writestr("metadata", meta)
        z.writestr("logic-1-1", bytes(bus.buf))
    print(f"Wrote {os.path.normpath(OUT)}: {len(bus.buf)} samples, "
          f"{len(bus.buf) / SAMPLE_RATE * 1000:.1f} ms at {SAMPLE_RATE // 1_000_000} MHz, "
          f"{os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
