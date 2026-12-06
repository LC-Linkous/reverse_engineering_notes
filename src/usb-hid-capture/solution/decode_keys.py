"""
decode_keys.py: turn the keyboards' HID reports back into what was typed.

    python solution/decode_keys.py               # from the demo folder
    python solution/decode_keys.py --timing      # also show how fast each keyboard typed

A boot keyboard report is 8 bytes: modifiers (bit 0 Left Ctrl, bit 1 Left
Shift, bit 2 Left Alt, bit 3 Left GUI, bits 4-7 the right-hand ones), a
reserved byte, then up to six keys currently held down. A key press is a
usage ID that's in this report but wasn't in the last one. Comparing with
the previous report (instead of reading byte 2) is what handles two keys
held at once.
"""

import argparse
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from usb_hid import DEFAULT, devices, parse, read_pcapng  # noqa: E402

PLAIN = {0x28: "\n", 0x2C: " ", 0x2D: "-", 0x2E: "=", 0x2F: "[", 0x30: "]", 0x31: "\\", 0x33: ";",
         0x34: "'", 0x35: "`", 0x36: ",", 0x37: ".", 0x38: "/"}
SHIFTED = {0x2D: "_", 0x2E: "+", 0x2F: "{", 0x30: "}", 0x31: "|", 0x33: ":", 0x34: '"', 0x35: "~",
           0x36: "<", 0x37: ">", 0x38: "?"}
for i in range(26):
    PLAIN[0x04 + i] = chr(ord("a") + i)
    SHIFTED[0x04 + i] = chr(ord("A") + i)
for i, (n, s) in enumerate(zip("1234567890", "!@#$%^&*()")):
    PLAIN[0x1E + i], SHIFTED[0x1E + i] = n, s


def keystrokes(packets, device):
    """Yield (time, modifiers, usage) for each new key press."""
    prev = set()
    t0 = packets[0][0]
    for ts, pkt in packets:
        p = parse(pkt)
        if p["device"] != device or p["transfer"] != 1 or not p["from_device"] or len(p["data"]) != 8:
            continue
        mods, keys = p["data"][0], {k for k in p["data"][2:] if k}
        for k in sorted(keys - prev):
            yield ts - t0, mods, k
        prev = keys


def render(strokes):
    text, raw = [], []
    for _, mods, k in strokes:
        shift = mods & 0x22
        if mods & 0x88:                                  # GUI (Windows key) combos
            raw.append(f"<WIN+{PLAIN.get(k, hex(k)).upper()}>")
            continue
        if k == 0x2A:                                    # backspace
            raw.append("<BKSP>")
            if text:
                text.pop()
            continue
        ch = (SHIFTED if shift else PLAIN).get(k, f"<0x{k:02x}>")
        raw.append(ch)
        text.append(ch)
    return "".join(raw), "".join(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--timing", action="store_true")
    a = ap.parse_args()
    packets = list(read_pcapng(a.file))
    for dev, info in sorted(devices(packets).items()):
        if info.get("protocol") != 1:
            continue
        strokes = list(keystrokes(packets, dev))
        raw, text = render(strokes)
        print(f"== device {dev}: {info.get('product')} (VID 0x{info['vid']:04x} PID 0x{info['pid']:04x}) ==")
        print(f"keys pressed, as sent:\n{raw}")
        print(f"after backspaces:\n{text}")
        if a.timing and len(strokes) > 1:
            gaps = [(b[0] - a_[0]) * 1000 for a_, b in zip(strokes, strokes[1:])]
            gaps = [g for g in gaps if g < 1000]          # ignore long pauses between commands
            print(f"time between key presses: median {statistics.median(gaps):.0f} ms, "
                  f"min {min(gaps):.0f} ms, max {max(gaps):.0f} ms, "
                  f"spread (stdev) {statistics.pstdev(gaps):.1f} ms; "
                  f"about {1000 / statistics.median(gaps):.0f} keys/s")
        print()


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:      # output piped into head, more, etc.
        raise SystemExit(0)
