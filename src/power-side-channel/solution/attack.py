"""
attack.py: recover the BenchLock PIN from power traces, one digit at a time.

    python solution/attack.py               # from the demo folder
    python solution/attack.py --repeat 4    # fewer captures per guess (noisier)

How it works: the keypad compares the guess digit by digit and stops at the
first wrong one. Every correct digit adds one more compare block (about
110 µs) before the reject beep. So for each position, try 0-9 with the digits
found so far, and keep the one whose activity runs longest.

This is a timing attack read off a power trace. 40 guesses at most instead of
10,000. (Here, with 8 captures each, about 320 captures.)
"""

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from device import capture          # noqa: E402
from compare import averaged, smooth  # noqa: E402


def activity_end(trace):
    busy = np.nonzero(smooth(trace, 31) > 0.25)[0]
    return int(busy[-1]) if len(busy) else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=8)
    a = ap.parse_args()

    known = ""
    for pos in range(4):
        scores = {}
        for d in "0123456789":
            guess = (known + d).ljust(4, "0")
            scores[d] = activity_end(averaged(guess, a.repeat))
        best = max(scores, key=scores.get)
        ranked = " ".join(f"{d}:{scores[d]}" for d in "0123456789")
        print(f"digit {pos + 1}: {ranked}  ->  {best}")
        known += best
        if pos == 3:
            break

    ok, _ = capture(known)
    print(f"PIN {known}: {'ACCEPTED' if ok else 'rejected'}")


if __name__ == "__main__":
    main()
