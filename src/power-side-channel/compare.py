"""
compare.py: capture several PIN guesses and overlay their power traces.

    python compare.py 0000 1000 2000 3000            # overlay four guesses -> compare.png
    python compare.py 0000 5000 --repeat 16          # average 16 captures each first
    python compare.py 0000 5000 --text               # no matplotlib? print a summary instead
    python compare.py 0000 5000 --noise 0.5          # a worse probe, a noisier bench

Each capture starts at a slightly different time, so the traces are lined up
on the first big bump (the keypad receiving the guess) before averaging or
plotting. That alignment step is the part worth reading: real side-channel
work spends a lot of its time on it.

Needs NumPy. The plot needs matplotlib; --text doesn't.
"""

import argparse

import numpy as np

from device import capture


def smooth(x, n=15):
    return np.convolve(x, np.ones(n) / n, mode="same")


def align(trace, threshold=0.5):
    """Shift the trace so the first smoothed crossing of `threshold` lands at sample 100."""
    start = int(np.argmax(smooth(trace) > threshold))
    shifted = np.full_like(trace, np.median(trace))
    offset = start - 100
    if offset >= 0:
        shifted[:len(trace) - offset] = trace[offset:]
    else:
        shifted[-offset:] = trace[:offset]
    return shifted


def averaged(guess, repeat, noise=0.12):
    traces = [align(capture(guess, noise=noise)[1]) for _ in range(repeat)]
    return np.mean(traces, axis=0)


def main():
    ap = argparse.ArgumentParser(description="Overlay the power traces of several PIN guesses.")
    ap.add_argument("guesses", nargs="+")
    ap.add_argument("--repeat", type=int, default=1, help="Captures to average per guess. Default: 1.")
    ap.add_argument("--noise", type=float, default=0.12, help="Probe noise level. Default: 0.12.")
    ap.add_argument("-o", "--output", default="compare.png")
    ap.add_argument("--text", action="store_true", help="Print a summary instead of plotting.")
    a = ap.parse_args()

    results = {g: averaged(g, a.repeat, a.noise) for g in a.guesses}

    if a.text:
        print("guess   activity ends at (µs, after alignment)")
        for g, tr in results.items():
            busy = np.nonzero(smooth(tr, 31) > 0.25)[0]
            print(f"{g}    {busy[-1] if len(busy) else 0}")
        return

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 4))
    for g, tr in results.items():
        ax.plot(tr, linewidth=0.8, label=g)
    ax.set_xlabel("time after alignment (µs)")
    ax.set_ylabel("power (arbitrary units)")
    ax.set_title(f"{len(results)} guesses, {a.repeat} capture(s) each")
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(a.output, dpi=110)
    print(f"Wrote {a.output}")


if __name__ == "__main__":
    main()
