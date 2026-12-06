"""
Generate the I2C capture for this demo: a microcontroller booting and
talking to a 24LC02B EEPROM (address 0x50) and an LM75B temperature sensor
(address 0x48) at 100 kHz, sampled at 2 MHz.

Writes two files with the same signals:
  ../boot-i2c.sr    sigrok session (opens directly in PulseView)
  ../boot-i2c.vcd   Value Change Dump (PulseView: File > Import; also GTKWave)

The channels are named D0 and D1, as a logic analyzer would name them. D0 is
SDA and D1 is SCL; working that out is part of the exercise.

Bus activity, in order:
  1. random read of the 32-byte config record at EEPROM 0x00
  2. LM75B temperature read (pointer 0x00, then 2 bytes)
  3. random read of 16 bytes at EEPROM 0x30 (a service code)
  4. page write of 8 bytes at EEPROM 0x18 (boot count + checksum)
  5. ACK polling: the EEPROM NAKs its address until the write cycle ends
  6. read back 4 bytes at 0x18 to check the write

    python make_capture.py
    python make_capture.py --boot-count 41 --service-code 2604
"""

import argparse
import io
import os
import struct
import zipfile

SAMPLE_RATE = 2_000_000
BIT_SAMPLES = 20  # 100 kHz SCL at 2 MHz
Q = BIT_SAMPLES // 4

EEPROM_ADDR, LM75_ADDR = 0x50, 0x48


class Bus:
    """Builds the waveform as a list of (SDA, SCL) samples."""

    def __init__(self):
        self.samples = []
        self.sda, self.scl = 1, 1

    def hold(self, n):
        self.samples.extend([(self.sda, self.scl)] * n)

    def idle_us(self, us):
        self.hold(us * SAMPLE_RATE // 1_000_000)

    def start(self):
        # SDA falls while SCL is high. Works for a repeated start too.
        if not self.scl:
            self.sda = 1; self.hold(Q)
            self.scl = 1; self.hold(Q)
        self.sda = 1; self.hold(Q)
        self.sda = 0; self.hold(Q * 2)
        self.scl = 0; self.hold(Q)

    def stop(self):
        self.sda = 0; self.hold(Q)
        self.scl = 1; self.hold(Q)
        self.sda = 1; self.hold(Q * 2)

    def bit(self, b):
        # Data changes while SCL is low and holds while SCL is high.
        self.sda = b; self.hold(Q)
        self.scl = 1; self.hold(Q * 2)
        self.scl = 0; self.hold(Q)

    def byte(self, value, ack=True):
        for i in range(7, -1, -1):
            self.bit((value >> i) & 1)
        self.bit(0 if ack else 1)  # 9th clock: 0 = ACK, 1 = NAK
        return ack

    # --- transactions ----------------------------------------------------

    def write(self, addr, data, stop=True):
        self.start()
        self.byte(addr << 1)
        for b in data:
            self.byte(b)
        if stop:
            self.stop()

    def read_bytes(self, addr, data):
        """Repeated start, address with the read bit, then the slave's bytes.
        The master ACKs each byte except the last, which it NAKs."""
        self.start()
        self.byte((addr << 1) | 1)
        for i, b in enumerate(data):
            self.byte(b, ack=(i < len(data) - 1))
        self.stop()

    def random_read(self, addr, word, data):
        self.write(addr, [word], stop=False)  # set the address pointer...
        self.read_bytes(addr, data)           # ...then repeated start and read

    def address_nak(self, addr):
        self.start()
        self.byte(addr << 1, ack=False)
        self.stop()


def eeprom_image(boot_count, service_code):
    mem = bytearray(b"\xff" * 256)
    rec = bytearray(32)
    rec[0:2] = b"BC"                                  # magic
    rec[2] = 0x02                                     # record version
    rec[3] = 0x05                                     # flags
    rec[4:14] = b"BC2-00417".ljust(10, b"\x00")       # serial number
    rec[14:20] = bytes([0x02, 0x00, 0x5E, 0x10, 0x04, 0x17])  # MAC address
    rec[20:22] = struct.pack("<h", -42)               # temperature offset, 0.01 C
    rec[22:24] = b"\x00\x00"
    rec[24:28] = struct.pack("<I", boot_count)        # boot count
    rec[28:31] = b"\xff\xff\xff"
    rec[31] = checksum(rec[:31])
    mem[0:32] = rec
    mem[0x30:0x40] = f"SVC:{service_code}".encode().ljust(16, b"\x00")
    return mem


def checksum(data):
    c = 0
    for b in data:
        c ^= b
    return c


def build(boot_count, service_code):
    mem = eeprom_image(boot_count, service_code)
    bus = Bus()
    bus.idle_us(400)

    # 1. config record
    bus.random_read(EEPROM_ADDR, 0x00, mem[0:32])
    bus.idle_us(250)

    # 2. temperature: 25.375 C -> 0x1960 (11-bit value in the top bits)
    bus.write(LM75_ADDR, [0x00], stop=False)
    bus.read_bytes(LM75_ADDR, [0x19, 0x60])
    bus.idle_us(250)

    # 3. service code
    bus.random_read(EEPROM_ADDR, 0x30, mem[0x30:0x40])
    bus.idle_us(300)

    # 4. page write: new boot count, untouched reserved bytes, new checksum
    mem[24:28] = struct.pack("<I", boot_count + 1)
    mem[31] = checksum(mem[:31])
    bus.write(EEPROM_ADDR, [0x18] + list(mem[0x18:0x20]))

    # 5. ACK polling while the EEPROM's internal write cycle runs (~3.5 ms)
    for _ in range(3):
        bus.idle_us(900)
        bus.address_nak(EEPROM_ADDR)
    bus.idle_us(900)

    # 6. read back the boot count (the ACK'd address byte starts this read)
    bus.random_read(EEPROM_ADDR, 0x18, mem[0x18:0x1C])
    bus.idle_us(500)
    return bus.samples


def write_sr(path, samples):
    """sigrok session file: a zip with metadata and raw 1-byte samples."""
    raw = bytes((sda << 0) | (scl << 1) for sda, scl in samples)
    meta = (
        "[global]\nsigrok version=0.5.2\n\n"
        "[device 1]\ncapturefile=logic-1\ntotal probes=2\n"
        f"samplerate={SAMPLE_RATE // 1_000_000} MHz\ntotal analog=0\n"
        "probe1=D0\nprobe2=D1\nunitsize=1\n"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version", "2")
        z.writestr("metadata", meta)
        z.writestr("logic-1-1", raw)


def write_vcd(path, samples):
    ns_per = 1_000_000_000 // SAMPLE_RATE
    out = io.StringIO()
    out.write("$date 2026-11-20 $end\n$version make_capture.py $end\n$timescale 1 ns $end\n")
    out.write("$scope module logic $end\n$var wire 1 ! D0 $end\n$var wire 1 \" D1 $end\n")
    out.write("$upscope $end\n$enddefinitions $end\n")
    prev = None
    for i, (sda, scl) in enumerate(samples):
        if (sda, scl) != prev:
            out.write(f"#{i * ns_per}\n")
            if prev is None or sda != prev[0]:
                out.write(f"{sda}!\n")
            if prev is None or scl != prev[1]:
                out.write(f"{scl}\"\n")
            prev = (sda, scl)
    out.write(f"#{len(samples) * ns_per}\n")
    with open(path, "w", newline="\n") as f:
        f.write(out.getvalue())


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Generate the I2C boot capture.")
    ap.add_argument("--boot-count", type=int, default=1186, help="Boot count before this boot. Default: 1186.")
    ap.add_argument("--service-code", default="7391", help="Four-digit service code in the EEPROM. Default: 7391.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "boot-i2c"),
                    help="Output path without extension. Default: ../boot-i2c")
    args = ap.parse_args()
    samples = build(args.boot_count, args.service_code)
    write_sr(args.output + ".sr", samples)
    write_vcd(args.output + ".vcd", samples)
    ms = len(samples) / SAMPLE_RATE * 1000
    print(f"Wrote {args.output}.sr and .vcd: {len(samples)} samples, {ms:.1f} ms at {SAMPLE_RATE // 1_000_000} MHz")


if __name__ == "__main__":
    main()
