"""
decode_adv.py: decode every device in lab-walk.pcapng.

    python solution/decode_adv.py        # from the demo folder

Prints what each device is, what it broadcasts, and the changes over the
minute: the band's step count and heart rate, the lock's state, and the
phone's address changes.
"""

import os
import struct
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ble_adv import DEFAULT, parse, read_pcapng  # noqa: E402

URL_SCHEMES = {0: "http://www.", 1: "https://www.", 2: "http://", 3: "https://"}
URL_CODES = [".com/", ".org/", ".edu/", ".net/", ".info/", ".biz/", ".gov/",
             ".com", ".org", ".edu", ".net", ".info", ".biz", ".gov"]


def addr_kind(a, random):
    if not random:
        return "public"
    top = int(a[:2], 16) >> 6
    return {0b11: "random static", 0b01: "resolvable private (RPA)", 0b00: "non-resolvable private"}.get(top, "reserved")


def describe(ads):
    out = []
    for t, d in ads:
        if t == 0xFF and d[:4] == b"\x4c\x00\x02\x15":
            u = d[4:20].hex()
            major, minor, power = struct.unpack(">HHb", d[20:25])
            out.append(f"iBeacon uuid={u[:8]}-{u[8:12]}-{u[12:16]}-{u[16:20]}-{u[20:]} major={major} "
                       f"minor={minor} power@1m={power} dBm")
        elif t == 0x16 and d[:2] == b"\xaa\xfe" and d[2] == 0x10:
            url = URL_SCHEMES[d[4]] + "".join(URL_CODES[c] if c < len(URL_CODES) else chr(c) for c in d[5:])
            out.append(f"Eddystone-URL {url} power@0m={struct.unpack('b', d[3:4])[0]} dBm")
        elif t == 0xFF and d[:2] == b"\xff\xff":
            out.append(f"test-company data {d[2:].hex()}")
        elif t == 0x09:
            out.append(f"name '{d.decode()}'")
        elif t == 0x19:
            out.append(f"appearance 0x{struct.unpack('<H', d)[0]:04x}")
        elif t == 0x07:
            u = d[::-1].hex()
            out.append(f"service {u[:8]}-{u[8:12]}-{u[12:16]}-{u[16:20]}-{u[20:]}")
        elif t == 0x0A:
            out.append(f"tx power {struct.unpack('b', d)[0]} dBm")
    return "; ".join(out)


def main():
    packets = list(read_pcapng(DEFAULT))
    t0 = packets[0][0]
    by_addr = defaultdict(list)
    for ts, pkt in packets:
        p = parse(pkt)
        by_addr[p["addr"]].append((ts - t0, p))

    print("== Devices ==")
    for a, rows in sorted(by_addr.items(), key=lambda kv: kv[1][0][0]):
        p = rows[0][1]
        adv = [r for r in rows if r[1]["type"] not in ("SCAN_REQ",)]
        gaps = sorted(b[0] - a_[0] for a_, b in zip(adv, adv[1:]) if b[1]["type"] == a_[1]["type"] != "SCAN_RSP")
        interval = gaps[len(gaps) // 2] if gaps else 0
        print(f"{a}  {addr_kind(a, p['tx_random']):<26} every {interval:.2f} s  {describe(adv[0][1]['ads'])}")

    print("\n== Band: steps and heart rate ==")
    for t, p in by_addr["f3:1a:6c:90:7a:2c"][::10]:
        d = dict(p["ads"])[0xFF]
        ver, steps, hr, batt = struct.unpack("<BHBB", d[2:7])
        print(f"{t:6.1f} s  steps {steps}  heart rate {hr}  battery {batt}%")

    print("\n== Lock: scan responses ==")
    for t, p in by_addr["e2:58:b1:04:3d:f7"]:
        if p["type"] == "SCAN_RSP":
            d = dict(p["ads"])[0xFF]
            print(f"{t:6.1f} s  fw {d[4] >> 4}.{d[4] & 15}  {'LOCKED' if d[5] else 'UNLOCKED'}  battery {d[6]}%")

    print("\n== Phone: same payload, new address ==")
    for a, rows in sorted(by_addr.items(), key=lambda kv: kv[1][0][0]):
        if addr_kind(a, True).startswith("resolvable"):
            ads = dict(rows[0][1]["ads"])
            print(f"{a}  {rows[0][0]:5.1f}-{rows[-1][0]:5.1f} s  manufacturer data {ads[0xFF].hex()}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:      # output piped into head, more, etc.
        raise SystemExit(0)
