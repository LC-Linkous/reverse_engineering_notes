"""
Reference OOK demodulator for the BenchBell recording, using only NumPy.

Steps: IQ -> magnitude -> smoothing -> threshold -> pulse and gap widths ->
short/long classification -> bits, grouped into frames by the long sync gap.

    python demod.py
    python demod.py ../benchbell_433.92M_250k.cu8 --rate 250000
"""

import argparse
import os
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load_cu8(path):
    raw = np.fromfile(path, dtype=np.uint8).astype(np.float32)
    return (raw[0::2] - 127.5) / 127.5 + 1j * (raw[1::2] - 127.5) / 127.5


def runs(on):
    """Return (level, start_index, length) for each run of equal values."""
    edges = np.flatnonzero(np.diff(on.astype(np.int8))) + 1
    starts = np.concatenate([[0], edges])
    lengths = np.diff(np.concatenate([starts, [len(on)]]))
    return [(bool(on[s]), int(s), int(n)) for s, n in zip(starts, lengths)]


def main():
    ap = argparse.ArgumentParser(description="Demodulate the BenchBell OOK recording.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "..", "benchbell_433.92M_250k.cu8"))
    ap.add_argument("--rate", type=float, default=250_000)
    a = ap.parse_args()

    iq = load_cu8(a.file)
    mag = np.abs(iq)
    smooth = np.convolve(mag, np.ones(10) / 10, mode="same")  # 40 us moving average
    lo, hi = np.percentile(smooth, 5), np.percentile(smooth, 99.5)
    threshold = (lo + hi) / 2
    on = smooth > threshold
    print(f"noise level {lo:.3f}, signal level {hi:.3f}, threshold {threshold:.3f}")

    us = lambda n: n / a.rate * 1e6
    pulses = [(s, us(n)) for lvl, s, n in runs(on) if lvl]
    gaps = [us(n) for lvl, s, n in runs(on) if not lvl]
    hist = Counter(int(round(w / 50) * 50) for _, w in pulses)
    print("pulse widths (us, to the nearest 50):", dict(sorted(hist.items())))
    print("gap widths over 5 ms:", sorted({round(g, -2) for g in gaps if g > 5000}))

    # A pulse followed by a gap of more than 5 ms is a sync pulse, and the 24
    # pulses after it are one frame. Short pulse = 0, long pulse = 1. The
    # last bit of a press is also followed by a long gap (silence), so a
    # frame that already has 23 bits takes that pulse as its 24th.
    seq = [(lvl, s, us(n)) for lvl, s, n in runs(on)]
    frames, current, t0 = [], None, 0
    for i, (lvl, s, w) in enumerate(seq):
        if not lvl:
            continue
        bit = 1 if w > 700 else 0
        gap_after = seq[i + 1][2] if i + 1 < len(seq) else 1e9
        if current is not None and len(current) < 24 and (gap_after <= 5000 or len(current) == 23):
            current.append(bit)
            if len(current) == 24:
                frames.append((t0, current))
                current = None
        elif gap_after > 5000:  # sync pulse: start a new frame
            current, t0 = [], s / a.rate

    print(f"\n{len(frames)} frames:")
    for t, bits in frames:
        v = int("".join(map(str, bits)), 2)
        print(f"  {t * 1000:8.1f} ms  {''.join(map(str, bits))}  0x{v:06X}  "
              f"id=0x{v >> 4:05X} button=0b{v & 0xF:04b}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # output piped into head, more, etc.
        raise SystemExit(0)
