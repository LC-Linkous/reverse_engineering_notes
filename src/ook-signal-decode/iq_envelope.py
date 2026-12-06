"""
Look at the envelope (signal strength over time) of an 8-bit IQ recording.

An RTL-SDR .cu8 file stores samples as interleaved unsigned bytes:
I0 Q0 I1 Q1 ... where 127.5 means zero. This script turns them into
complex numbers, takes the magnitude, and shows it, so you can see pulses
without any radio software. Measuring the pulses and turning them into
bits is up to you.

    python iq_envelope.py                                 # whole file, as an image
    python iq_envelope.py --start 120 --length 50         # 50 ms starting at 120 ms
    python iq_envelope.py --start 131 --length 5 --text   # print it instead of plotting

The image needs matplotlib (pip install matplotlib); --text doesn't.
"""

import argparse
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "benchbell_433.92M_250k.cu8")


def load_cu8(path):
    raw = np.fromfile(path, dtype=np.uint8).astype(np.float32)
    return (raw[0::2] - 127.5) / 127.5 + 1j * (raw[1::2] - 127.5) / 127.5


def main():
    ap = argparse.ArgumentParser(description="Show the envelope of an 8-bit IQ (.cu8) recording.")
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--rate", type=float, default=250_000, help="Sample rate in Hz. Default: 250000.")
    ap.add_argument("--start", type=float, default=0, help="Start time in ms. Default: 0.")
    ap.add_argument("--length", type=float, default=None, help="Length in ms. Default: to the end.")
    ap.add_argument("--text", action="store_true", help="Print a text chart (one row per 20 us) instead of plotting.")
    ap.add_argument("-o", "--output", default="envelope.png", help="Image file to write. Default: envelope.png")
    a = ap.parse_args()

    iq = load_cu8(a.file)
    first = int(a.start / 1000 * a.rate)
    last = len(iq) if a.length is None else min(len(iq), first + int(a.length / 1000 * a.rate))
    mag = np.abs(iq[first:last])
    t_ms = (np.arange(first, last) / a.rate) * 1000
    print(f"{len(iq)} samples ({len(iq) / a.rate:.3f} s); showing {t_ms[0]:.3f}-{t_ms[-1]:.3f} ms")
    print(f"magnitude: min {mag.min():.3f}, median {np.median(mag):.3f}, max {mag.max():.3f}")

    if a.text:
        step = max(1, int(a.rate * 20e-6))  # one row per 20 us
        for i in range(0, len(mag), step):
            m = mag[i:i + step].mean()
            print(f"{t_ms[i]:10.3f} ms  {m:5.3f}  {'#' * int(m * 60)}")
        return

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(t_ms, mag, linewidth=0.6)
    ax.set_xlabel("time (ms)")
    ax.set_ylabel("magnitude")
    ax.set_title(os.path.basename(a.file))
    fig.tight_layout()
    fig.savefig(a.output, dpi=120)
    print(f"Wrote {a.output}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:  # output piped into head, more, etc.
        raise SystemExit(0)
