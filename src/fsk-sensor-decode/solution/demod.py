"""
Reference demodulator for the BenchTemp TH-3 recording.

    python solution/demod.py                    # from the demo folder
    python solution/demod.py other.cu8 --raw    # just the bytes after the sync word

Steps: FM-discriminate (phase change per sample), find bursts by signal
strength, slice each burst at its own midpoint frequency (so a transmitter
that's off-center doesn't matter), sample once per bit, find the sync word,
and read the payload.
"""

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fsk_view import DEFAULT, inst_freq, load_cu8  # noqa: E402

BITRATE = 9600
SYNC = [int(c) for c in "0010110111010100"]   # 0x2DD4


def crc8(data, poly=0x07, init=0x00):
    c = init
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def bursts(mag, rate, threshold):
    on = mag > threshold
    on = np.convolve(on, np.ones(50), mode="same") > 25      # bridge single-sample dropouts
    edges = np.flatnonzero(np.diff(on.astype(np.int8)))
    starts, ends = edges[0::2] + 1, edges[1::2] + 1
    return [(s, e) for s, e in zip(starts, ends) if (e - s) / rate > 0.002]


def slice_bits(freq, rate):
    mid = (np.percentile(freq, 10) + np.percentile(freq, 90)) / 2
    hard = (freq > mid).astype(np.int8)
    spb = rate / BITRATE
    # Line up on the first transition, then sample in the middle of each bit.
    first = int(np.argmax(hard != hard[0]))
    phase = first % spb
    idx = (phase + spb / 2 + np.arange(int((len(hard) - phase) / spb)) * spb).astype(int)
    idx = idx[idx < len(hard)]
    return hard[idx].tolist(), mid


def find(bits, pattern):
    n = len(pattern)
    for i in range(len(bits) - n + 1):
        if bits[i:i + n] == pattern:
            return i
    return -1


def to_bytes(bits):
    return bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits) - 7, 8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--rate", type=float, default=250_000)
    ap.add_argument("--raw", action="store_true", help="Print the bytes after the sync word, nothing else.")
    a = ap.parse_args()

    iq = load_cu8(a.file)
    mag = np.convolve(np.abs(iq), np.ones(8) / 8, mode="same")
    thr = 2.5 * np.median(mag)            # the noise floor, with margin
    freq = inst_freq(iq, a.rate)
    for s, e in bursts(mag, a.rate, thr):
        f = np.convolve(freq[s:e], np.ones(6) / 6, mode="same")
        bits, mid = slice_bits(f, a.rate)
        at = find(bits, SYNC)
        t = s / a.rate * 1000
        if at < 0:
            print(f"{t:8.1f} ms  no sync word")
            continue
        data = to_bytes(bits[at + 16:])
        if a.raw:
            print(f"{t:8.1f} ms  {data.hex()}")
            continue
        p = data[:7]
        ok = crc8(p[:6]) == p[6]
        temp = int.from_bytes(p[3:5], "big", signed=True) / 10
        print(f"{t:8.1f} ms  center {mid / 1000:+5.1f} kHz  {p.hex()}  model {p[0]:02X} id {p[1]:02X} "
              f"ch{(p[2] & 3) + 1} batt {'LOW' if p[2] & 0x80 else 'ok '} {temp:5.1f} C {p[5]:3d}%  "
              f"CRC {'ok' if ok else 'BAD'}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
