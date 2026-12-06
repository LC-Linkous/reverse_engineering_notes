"""
Reference I2C decoder for the capture, in plain Python (no sigrok needed).

Reads a sigrok .sr session, finds START / STOP conditions and the bits
clocked on each rising SCL edge, and prints one line per transaction with a
timestamp, so you can check your PulseView reading and measure timing.

    python decode_i2c.py                       # ../boot-i2c.sr, SDA=D0, SCL=D1
    python decode_i2c.py capture.sr --sda D1 --scl D0
"""

import argparse
import configparser
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sr(path):
    with zipfile.ZipFile(path) as z:
        meta = configparser.ConfigParser()
        meta.read_string(z.read("metadata").decode())
        dev = meta["device 1"]
        rate_txt = dev["samplerate"].split()
        mult = {"Hz": 1, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9}[rate_txt[1]]
        rate = float(rate_txt[0]) * mult
        names = {dev[f"probe{i}"]: i - 1 for i in range(1, int(dev["total probes"]) + 1)}
        base = dev["capturefile"]
        chunks = sorted((n for n in z.namelist() if n.startswith(base + "-")),
                        key=lambda n: int(n.rsplit("-", 1)[1]))
        data = b"".join(z.read(n) for n in chunks)
    return rate, names, data


def decode(rate, data, sda_bit, scl_bit):
    """Yield (time_s, event) where event is 'S', 'Sr', 'P', or (byte, acked)."""
    prev_sda = prev_scl = 1
    bits, in_frame, started = [], False, False
    for i, b in enumerate(data):
        sda, scl = (b >> sda_bit) & 1, (b >> scl_bit) & 1
        t = i / rate
        if scl and prev_scl and sda != prev_sda:  # SDA moved while SCL high
            if not sda:
                yield t, "Sr" if in_frame else "S"
                in_frame, bits = True, []
            else:
                yield t, "P"
                in_frame, bits = False, []
        elif scl and not prev_scl and in_frame:  # rising SCL: sample a bit
            bits.append(sda)
            if len(bits) == 9:
                value = int("".join(map(str, bits[:8])), 2)
                yield t, (value, bits[8] == 0)
                bits = []
        prev_sda, prev_scl = sda, scl


def transactions(events):
    """Group events from one START to its STOP."""
    cur, t0 = [], None
    for t, ev in events:
        if ev == "S":
            cur, t0 = ["S"], t
        elif ev == "P":
            cur.append("P")
            yield t0, t, cur
            cur = []
        else:
            cur.append(ev)


def describe(parts):
    out, expect_addr = [], False
    for p in parts:
        if p in ("S", "Sr"):
            out.append(p)
            expect_addr = True
        elif p == "P":
            out.append("P")
        else:
            value, ack = p
            tag = "" if ack else "(NAK)"
            if expect_addr:
                rw = "R" if value & 1 else "W"
                out.append(f"[0x{value >> 1:02X} {rw}]{tag}")
                expect_addr = False
            else:
                out.append(f"{value:02X}{tag}")
    return " ".join(out)


def main():
    ap = argparse.ArgumentParser(description="Decode I2C from a sigrok .sr file.")
    ap.add_argument("file", nargs="?", default=os.path.join(HERE, "..", "boot-i2c.sr"))
    ap.add_argument("--sda", default="D0")
    ap.add_argument("--scl", default="D1")
    a = ap.parse_args()
    rate, names, data = load_sr(a.file)
    print(f"{len(data)} samples at {rate / 1e6:g} MHz; SDA={a.sda}, SCL={a.scl}\n")
    for t0, t1, parts in transactions(decode(rate, data, names[a.sda], names[a.scl])):
        print(f"{t0 * 1000:8.3f} ms  ({(t1 - t0) * 1e6:6.0f} us)  {describe(parts)}")


if __name__ == "__main__":
    main()
