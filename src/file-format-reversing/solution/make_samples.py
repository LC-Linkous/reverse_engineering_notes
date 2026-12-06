"""
make_samples.py: build the .bcap sample files in ../samples/ and ../notes.txt.

.bcap is a made-up binary capture format for this exercise: a (fictional)
BenchLab bench recorder writes instrument readings to it. The format is
documented in SPEC.md; this script is the only "documentation" the student
isn't given.

The samples are chosen so that diffing them reveals the layout: they differ
in channel count, sample count, device name, sample rate, and flags, one or
two at a time. notes.txt records what each file contains, the way a lab
notebook would, without saying anything about the bytes.

    python make_samples.py
"""

import math
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "samples")
NOTES = os.path.join(HERE, "..", "notes.txt")

MAGIC = b"BCAP"
VERSION = 2
UNITS = {"V": 0, "A": 1, "degC": 2, "raw": 3}
UNIT_NAME = {v: k for k, v in UNITS.items()}


def header(flags, channels, rate, nsamples, start_us, device):
    dev = device.encode("ascii")[:16].ljust(16, b"\x00")
    return struct.pack("<4sHHHHIIQ16sI",
                       MAGIC, VERSION, flags, len(channels), 0,
                       rate, nsamples, start_us, dev, 0)


def channel_table(channels):
    out = b""
    for name, unit, scale in channels:
        out += struct.pack("<6sHf", name.encode("ascii")[:6].ljust(6, b"\x00"), UNITS[unit], scale)
    return out


def samples_block(channels, rate, nsamples, waves):
    """waves[i](t_seconds) -> engineering value for channel i; stored as int16 raw = value/scale."""
    rows = b""
    for n in range(nsamples):
        t = n / rate
        for i, (_, _, scale) in enumerate(channels):
            raw = int(round(waves[i](t) / scale))
            raw = max(-32768, min(32767, raw))
            rows += struct.pack("<h", raw)
    return rows


def build(flags, channels, rate, nsamples, start_us, device, waves):
    body = header(flags, channels, rate, nsamples, start_us, device)
    body += channel_table(channels)
    body += samples_block(channels, rate, nsamples, waves)
    return body + struct.pack("<I", zlib.crc32(body) & 0xFFFFFFFF)


def write(name, data):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(data)
    return len(data)


def main():
    files = []

    # 1: the baseline. 2 channels, 50 samples, 1 kHz, calibrated.
    ch = [("CH1", "V", 0.001), ("CH2", "V", 0.001)]
    waves = [lambda t: 1.65 + 1.6 * math.sin(2 * math.pi * 50 * t),
             lambda t: 1.65 + 1.6 * math.sin(2 * math.pi * 50 * t + math.pi / 2)]
    n = write("capture_01.bcap", build(0x0001, ch, 1000, 50, 1_700_000_000_000_000, "BL-204", waves))
    files.append(("capture_01.bcap", n,
                  "2 channels (CH1, CH2), 50 samples at 1 kHz, device BL-204, calibrated. "
                  "Both channels in volts: 50 Hz sine around 1.65 V, CH2 a quarter cycle ahead of CH1."))

    # 2: same as 1 but 3 channels (third is temperature) and 120 samples.
    ch = [("CH1", "V", 0.001), ("CH2", "V", 0.001), ("TEMP", "degC", 0.01)]
    waves = waves + [lambda t: 24.0 + 0.5 * t]
    n = write("capture_02.bcap", build(0x0001, ch, 1000, 120, 1_700_000_000_500_000, "BL-204", waves))
    files.append(("capture_02.bcap", n,
                  "3 channels (CH1, CH2 in volts, TEMP in degrees C), 120 samples at 1 kHz, "
                  "device BL-204, calibrated. TEMP drifts slowly upward from about 24 C."))

    # 3: different device, different rate, not calibrated, and the events flag set.
    ch = [("CH1", "A", 0.0005)]
    waves = [lambda t: 0.4 + 0.3 * math.sin(2 * math.pi * 10 * t)]
    n = write("capture_03.bcap", build(0x0002, ch, 500, 200, 1_700_003_600_000_000, "BL-915-X", waves))
    files.append(("capture_03.bcap", n,
                  "1 channel (CH1 in amps), 200 samples at 500 Hz, device BL-915-X, "
                  "NOT calibrated, event-marking enabled. CH1 is a 10 Hz current ripple around 0.4 A."))

    # 4: a long single-channel raw capture, high rate.
    ch = [("PROBE", "raw", 1.0)]
    waves = [lambda t: 2000 * math.sin(2 * math.pi * 120 * t)]
    n = write("capture_04.bcap", build(0x0000, ch, 8000, 400, 1_700_007_200_000_000, "BL-915-X", waves))
    files.append(("capture_04.bcap", n,
                  "1 channel (PROBE, raw counts, no scaling), 400 samples at 8 kHz, "
                  "device BL-915-X, not calibrated. A 120 Hz waveform."))

    # 5: like 1 but with one byte of the CRC wrong on purpose, for the verify step.
    good = build(0x0001, [("CH1", "V", 0.001), ("CH2", "V", 0.001)], 1000, 50,
                 1_700_010_800_000_000, "BL-204",
                 [lambda t: 1.65 + 1.6 * math.sin(2 * math.pi * 50 * t),
                  lambda t: 1.65 + 1.6 * math.sin(2 * math.pi * 50 * t + math.pi / 2)])
    bad = bytearray(good)
    bad[len(good) // 2] ^= 0x01            # flip one bit in the data
    n = write("capture_05.bcap", bytes(bad))
    files.append(("capture_05.bcap", n,
                  "Same settings as capture_01 (2 channels, 50 samples, 1 kHz, BL-204), but this "
                  "file was flagged as possibly corrupted on copy. Is it? The format has a way to check."))

    with open(NOTES, "w", encoding="utf-8") as f:
        f.write("BenchLab .bcap captures - lab notebook\n")
        f.write("=" * 40 + "\n\n")
        f.write("What each file is supposed to contain. Nothing here says how the\n")
        f.write("bytes are laid out; that's what you're working out.\n\n")
        f.write("\n".join(f"{name}  ({size} bytes)\n    {desc}\n" for name, size, desc in files))

    print(f"Wrote {len(files)} files to {os.path.normpath(OUT)} and {os.path.normpath(NOTES)}")


if __name__ == "__main__":
    main()
