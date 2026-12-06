"""
Look at the frequency (not the strength) of an 8-bit IQ recording over time.

An FSK transmitter is always on while it sends; it carries bits by switching
between two frequencies. So the envelope that shows OOK pulses (see the
ook-signal-decode demo) is just a flat block here. This script works out the
instantaneous frequency instead: the change in phase from one sample to the
next. That's an FM discriminator, the core of an FSK receiver.

    python fsk_view.py                                   # whole file: strength and frequency
    python fsk_view.py --start 50 --length 12            # one packet
    python fsk_view.py --start 50 --length 1.5 --text    # the first few bits, as text

Turning the frequency into bits (and the bits into bytes) is up to you.
The image needs matplotlib (pip install matplotlib); --text doesn't.
"""

import argparse
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "benchtemp_433.92M_250k.cu8")


def load_cu8(path):
    raw = np.fromfile(path, dtype=np.uint8).astype(np.float32)
    return (raw[0::2] - 127.5) / 127.5 + 1j * (raw[1::2] - 127.5) / 127.5


def inst_freq(iq, rate):
    """Frequency of each sample relative to the center, in Hz."""
    d = np.angle(iq[1:] * np.conj(iq[:-1]))
    return np.concatenate([[0.0], d]) * rate / (2 * np.pi)


def main():
    ap = argparse.ArgumentParser(description="Show the frequency of an 8-bit IQ (.cu8) recording over time.")
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--rate", type=float, default=250_000, help="Sample rate in Hz. Default: 250000.")
    ap.add_argument("--start", type=float, default=0, help="Start time in ms. Default: 0.")
    ap.add_argument("--length", type=float, default=None, help="Length in ms. Default: to the end.")
    ap.add_argument("--text", action="store_true", help="Print one row per 20 us instead of plotting.")
    ap.add_argument("-o", "--output", default="fsk.png", help="Image file to write. Default: fsk.png")
    a = ap.parse_args()

    iq = load_cu8(a.file)
    first = int(a.start / 1000 * a.rate)
    last = len(iq) if a.length is None else min(len(iq), first + int(a.length / 1000 * a.rate))
    seg = iq[first:last]
    mag = np.abs(seg)
    freq = inst_freq(seg, a.rate)
    # Where there's no signal, the "frequency" is just noise; blank it out.
    freq_shown = np.where(mag > 2.5 * np.median(np.abs(iq)), freq, np.nan)
    t_ms = (np.arange(first, last) / a.rate) * 1000
    print(f"{len(iq)} samples ({len(iq) / a.rate:.3f} s); showing {t_ms[0]:.3f}-{t_ms[-1]:.3f} ms")

    if a.text:
        step = max(1, int(a.rate * 20e-6))
        for i in range(0, len(seg), step):
            m = mag[i:i + step].mean()
            f = np.nanmean(freq_shown[i:i + step]) if not np.all(np.isnan(freq_shown[i:i + step])) else None
            if f is None:
                print(f"{t_ms[i]:10.3f} ms  (no signal)")
            else:
                col = int((f + 100_000) / 200_000 * 50)
                bar = [" "] * 51
                bar[25] = "|"
                bar[max(0, min(50, col))] = "*"
                print(f"{t_ms[i]:10.3f} ms  {f / 1000:7.1f} kHz  {''.join(bar)}")
        return

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 6), sharex=True)
    ax1.plot(t_ms, mag, linewidth=0.6)
    ax1.set_ylabel("magnitude")
    ax1.set_title(os.path.basename(a.file))
    ax2.plot(t_ms, freq_shown / 1000, linewidth=0.6)
    ax2.set_ylabel("frequency offset (kHz)")
    ax2.set_xlabel("time (ms)")
    ax2.axhline(0, color="gray", linewidth=0.5)
    fig.tight_layout()
    fig.savefig(a.output, dpi=120)
    print(f"Wrote {a.output}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
