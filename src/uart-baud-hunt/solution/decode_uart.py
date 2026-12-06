"""
Reference UART decoder for the capture, in plain Python (no sigrok needed).

1. Measures the low pulses on a channel (each is a whole number of bits),
   works out the average bit time, and so the baud rate: 1 / (bit time).
2. Decodes the channel as 8N1 at the nearest standard rate (or --baud).

    python decode_uart.py                    # ../boot-uart.sr, channel D0
    python decode_uart.py --channel D1       # what was typed
    python decode_uart.py --baud 9600        # see what a wrong rate looks like
"""

import argparse
import configparser
import os
import zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
STANDARD = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]


def load_sr(path):
    with zipfile.ZipFile(path) as z:
        meta = configparser.ConfigParser()
        meta.read_string(z.read("metadata").decode())
        dev = meta["device 1"]
        value, unit = dev["samplerate"].split()
        rate = float(value) * {"Hz": 1, "kHz": 1e3, "MHz": 1e6}[unit]
        names = {dev[f"probe{i}"]: i - 1 for i in range(1, int(dev["total probes"]) + 1)}
        chunks = sorted((n for n in z.namelist() if n.startswith(dev["capturefile"] + "-")),
                        key=lambda n: int(n.rsplit("-", 1)[1]))
        return rate, names, b"".join(z.read(n) for n in chunks)


def runs(bits):
    """(level, length) for each run of equal samples."""
    out, start = [], 0
    for i in range(1, len(bits)):
        if bits[i] != bits[i - 1]:
            out.append((bits[start], i - start))
            start = i
    out.append((bits[start], len(bits) - start))
    return out


def estimate_baud(bits, rate):
    """Estimate the bit time from the LOW pulses.

    A low pulse is a start bit plus any 0 data bits after it, so it's always a
    whole number of bits long. (High pulses can include idle time between
    characters, so they aren't.) Take the shortest low pulse as a first guess
    at one bit, work out how many bits each low pulse is, and divide the total
    time by the total bits. Averaging many pulses beats measuring one, which is
    only accurate to a sample.
    """
    lows = [n for level, n in runs(bits)[1:-1] if level == 0]
    if not lows:
        return None, None
    guess = min(w for w, c in Counter(lows).most_common(6))
    counts = [max(1, round(w / guess)) for w in lows]
    keep = [(w, k) for w, k in zip(lows, counts) if k <= 9]
    bit_samples = sum(w for w, _ in keep) / sum(k for _, k in keep)
    measured = rate / bit_samples
    nearest = min(STANDARD, key=lambda b: abs(b - measured) / b)
    return measured, nearest


def decode(bits, rate, baud):
    bit = rate / baud
    i, out = 0, []
    n = len(bits)
    while i < n - 1:
        if bits[i] == 1 and bits[i + 1] == 0:           # falling edge: start bit
            start = i + 1
            mid = start + bit / 2
            if bits[int(mid)] != 0:
                i += 1
                continue
            value = 0
            for k in range(8):
                pos = int(mid + (k + 1) * bit)
                if pos >= n:
                    return out
                value |= bits[pos] << k
            stop = int(mid + 9 * bit)
            framing_ok = stop < n and bits[stop] == 1
            out.append((start / rate, value, framing_ok))
            i = int(mid + 9 * bit)
        else:
            i += 1
    return out


def main():
    ap = argparse.ArgumentParser(description="Estimate the baud rate and decode a UART line from a .sr file.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "..", "boot-uart.sr"))
    ap.add_argument("--channel", default="D0")
    ap.add_argument("--baud", type=int, help="Decode at this rate instead of the estimate.")
    a = ap.parse_args()
    rate, names, raw = load_sr(a.file)
    bits = bytes((b >> names[a.channel]) & 1 for b in raw)
    measured, nearest = estimate_baud(bits, rate)
    if measured:
        print(f"Bit time: {rate / measured:.2f} samples = {1e6 / measured:.2f} us"
              f" -> {measured:.0f} baud; nearest standard rate {nearest}")
    baud = a.baud or nearest
    chars = decode(bits, rate, baud)
    bad = sum(1 for _, _, ok in chars if not ok)
    print(f"Decoded {len(chars)} characters at {baud} baud, 8N1; {bad} framing errors\n")
    text = "".join(chr(v) if (32 <= v < 127 or v in (10, 13)) else "." for _, v, _ in chars)
    print(text.replace("\r\n", "\n").replace("\r", "\n"))


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
