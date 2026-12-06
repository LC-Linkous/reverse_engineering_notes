"""
ble_adv.py: list the Bluetooth LE advertisements in a pcapng capture.

Plain Python, no packages. Use it alongside Wireshark, or instead of it.

    python ble_adv.py                              # one line per packet
    python ble_adv.py --summary                    # one line per address
    python ble_adv.py --addr e2:58:b1:04:3d:f7     # one device's packets
    python ble_adv.py --addr e2:58 --ad            # ...with each AD structure split out
    python ble_adv.py --rssi                       # average signal strength per address, every 5 s

Each advertisement's payload is a list of AD structures: [length][type][data].
This script splits them apart and prints each one's type and raw bytes.
What the bytes mean is up to you.

Reads pcapng files with link type 256 (BLUETOOTH_LE_LL_WITH_PHDR), the
format the nRF Sniffer and similar tools save.
"""

import argparse
import os
import struct
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "lab-walk.pcapng")

PDU_TYPES = {0: "ADV_IND", 1: "ADV_DIRECT_IND", 2: "ADV_NONCONN_IND", 3: "SCAN_REQ",
             4: "SCAN_RSP", 5: "CONNECT_IND", 6: "ADV_SCAN_IND"}
AD_TYPES = {0x01: "Flags", 0x02: "16-bit UUIDs (partial)", 0x03: "16-bit UUIDs", 0x06: "128-bit UUIDs (partial)",
            0x07: "128-bit UUIDs", 0x08: "Short name", 0x09: "Name", 0x0A: "TX power",
            0x16: "Service data (16-bit)", 0x19: "Appearance", 0xFF: "Manufacturer data"}
CHANNEL = {0: 37, 12: 38, 39: 39}


def read_pcapng(path):
    """Yield (timestamp_seconds, packet_bytes) for each packet. Assumes microsecond timestamps."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    while pos + 12 <= len(data):
        btype, blen = struct.unpack_from("<II", data, pos)
        if btype == 6:                                  # Enhanced Packet Block
            _, hi, lo, cap, _ = struct.unpack_from("<IIIII", data, pos + 8)
            yield ((hi << 32) | lo) / 1e6, data[pos + 28:pos + 28 + cap]
        pos += blen


def addr(b):
    return ":".join(f"{x:02x}" for x in b[::-1])


def parse(pkt):
    """Split one packet into its fields."""
    rf_chan, rssi = pkt[0], struct.unpack("b", pkt[1:2])[0]
    ll = pkt[10:]
    hdr, length = ll[4], ll[5]
    payload = ll[6:6 + length]
    p = {"channel": CHANNEL.get(rf_chan, rf_chan), "rssi": rssi, "type": PDU_TYPES.get(hdr & 0x0F, hdr & 0x0F),
         "tx_random": bool(hdr & 0x40), "rx_random": bool(hdr & 0x80), "ads": []}
    if p["type"] == "SCAN_REQ":
        p["addr"], p["target"] = addr(payload[0:6]), addr(payload[6:12])
        return p
    p["addr"] = addr(payload[0:6])
    rest = payload[6:]
    while len(rest) >= 2 and rest[0]:
        n = rest[0]
        p["ads"].append((rest[1], bytes(rest[2:1 + n])))
        rest = rest[1 + n:]
    return p


def main():
    ap = argparse.ArgumentParser(description="List BLE advertisements in a pcapng file.")
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--summary", action="store_true", help="One line per address.")
    ap.add_argument("--addr", help="Only packets to or from addresses starting with this.")
    ap.add_argument("--ad", action="store_true", help="Print each AD structure on its own line.")
    ap.add_argument("--rssi", action="store_true", help="Average signal strength per address, in 5-second bins.")
    a = ap.parse_args()

    packets = list(read_pcapng(a.file))
    t0 = packets[0][0]
    if a.summary:
        seen = defaultdict(list)
        for ts, pkt in packets:
            p = parse(pkt)
            seen[p["addr"]].append((ts - t0, p))
        print("address              first    last  count  type             rssi (first -> last)")
        for ad_, rows in sorted(seen.items(), key=lambda kv: kv[1][0][0]):
            first, last = rows[0][0], rows[-1][0]
            types = sorted({p["type"] for _, p in rows})
            head = sum(p["rssi"] for _, p in rows[:5]) / min(5, len(rows))
            tail = sum(p["rssi"] for _, p in rows[-5:]) / min(5, len(rows))
            print(f"{ad_}  {first:6.1f}  {last:6.1f}  {len(rows):5d}  {'/'.join(types):<16} {head:5.0f} -> {tail:5.0f}")
        return

    if a.rssi:
        bins = defaultdict(lambda: defaultdict(list))
        for ts, pkt in packets:
            p = parse(pkt)
            if p["type"] != "SCAN_REQ":
                bins[p["addr"]][int((ts - t0) // 5)].append(p["rssi"])
        last = int((packets[-1][0] - t0) // 5)
        print("address            " + "".join(f"{k * 5:>5}s" for k in range(last + 1)))
        for ad_, b in bins.items():
            cells = [f"{sum(b[k]) / len(b[k]):6.0f}" if b.get(k) else "     ." for k in range(last + 1)]
            print(f"{ad_}  " + "".join(cells))
        return

    for ts, pkt in packets:
        p = parse(pkt)
        if a.addr and not (p["addr"].startswith(a.addr.lower()) or p.get("target", "").startswith(a.addr.lower())):
            continue
        line = f"{ts - t0:8.3f}  ch{p['channel']}  {p['rssi']:4d} dBm  {p['type']:<15} {p['addr']}"
        if p["type"] == "SCAN_REQ":
            print(f"{line}  -> {p['target']}")
            continue
        if not a.ad:
            print(f"{line}  " + " ".join(f"[{t:02x}]{d.hex()}" for t, d in p["ads"]))
            continue
        print(line)
        for t, d in p["ads"]:
            print(f"{'':12}0x{t:02x} {AD_TYPES.get(t, '?'):<22} {d.hex()}")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
