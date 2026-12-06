"""
device.py: plays the part of a (made-up) BenchLock keypad's microcontroller.

You send it a 4-digit PIN guess; it answers "accepted" or "rejected", and a
current probe on its power pin records a power trace of the check. Treat this
file as the chip: the PIN is in here, the same way it's inside a real chip,
and reading it out of the code is like decapping the chip. The point of the
exercise is to get it from the power traces instead.

From the command line:

    python device.py 1234                       # try a PIN, save trace.npy
    python device.py 1234 --plot trace.png      # ...and plot it (needs matplotlib)
    python device.py 1234 --repeat 20           # 20 captures in one file, shape (20, samples)

From Python (for writing an attack):

    from device import capture
    accepted, trace = capture("1234")           # trace: NumPy array, one sample per microsecond

Each capture has measurement noise and starts at a slightly different time,
like a real scope triggering on the keypad's serial line.
"""

import argparse
import random

import numpy as np

SAMPLES = 2000          # 2 ms at 1 MS/s
_K = 0xA7
_P = bytes([147, 159, 149, 145])   # the PIN, lightly hidden

_rng = random.Random()


def _pin():
    return bytes(b ^ _K for b in _P).decode()


def _bump(trace, start, width, height):
    x = np.arange(width)
    trace[start:start + width] += height * np.sin(np.pi * (x + 0.5) / width)


def capture(guess, noise=0.12, seed=None):
    """Run one PIN check. Returns (accepted, trace)."""
    guess = str(guess)
    if len(guess) != 4 or not guess.isdigit():
        raise ValueError("a guess is exactly four digits, like '0420'")
    rng = random.Random(seed) if seed is not None else _rng
    nprng = np.random.default_rng(rng.getrandbits(32))
    t = np.full(SAMPLES + 200, 0.10)
    pos = 120 + rng.randint(-25, 25)                  # trigger jitter

    _bump(t, pos, 60, 0.9)                            # receive the guess over serial
    pos += 90
    pin = _pin()
    accepted = True
    for i in range(4):                                # digit-by-digit, early exit
        _bump(t, pos, 30, 0.6)                        # load both digits
        _bump(t, pos + 35, 20, 0.5 + 0.03 * bin(ord(guess[i])).count("1"))   # compare
        _bump(t, pos + 60, 15, 0.4)                   # branch
        pos += 110
        if guess[i] != pin[i]:
            accepted = False
            break
    if accepted:
        for k in range(6):                            # unlock: drive the motor
            _bump(t, pos + 40 + k * 130, 110, 1.4)
    else:
        _bump(t, pos + 30, 200, 0.35)                 # reject: beep and blink
        _bump(t, pos + 300, 200, 0.35)
    t = t[:SAMPLES] + nprng.normal(0, noise, SAMPLES)
    return accepted, t.astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description="Try a PIN on the simulated keypad and record its power trace.")
    ap.add_argument("guess")
    ap.add_argument("--repeat", type=int, default=1, help="Captures to record. Default: 1.")
    ap.add_argument("-o", "--output", default="trace.npy", help="Where to save the trace(s). Default: trace.npy")
    ap.add_argument("--plot", metavar="PNG", help="Also plot the first capture to this image file.")
    a = ap.parse_args()
    results = [capture(a.guess) for _ in range(a.repeat)]
    accepted = results[0][0]
    traces = np.stack([tr for _, tr in results]) if a.repeat > 1 else results[0][1]
    np.save(a.output, traces)
    print(f"PIN {a.guess}: {'ACCEPTED' if accepted else 'rejected'}; saved {a.output} {traces.shape}")
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(12, 3.2))
        ax.plot(results[0][1], linewidth=0.7)
        ax.set_xlabel("time (µs)")
        ax.set_ylabel("power (arbitrary units)")
        ax.set_title(f"guess {a.guess}")
        fig.tight_layout()
        fig.savefig(a.plot, dpi=110)
        print(f"Wrote {a.plot}")


if __name__ == "__main__":
    main()
