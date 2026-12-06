"""
usb_hid.py: list the USB devices and HID reports in a USBPcap capture.

Plain Python, no packages. Use it alongside Wireshark, or instead of it.

    python usb_hid.py --devices              # each device's IDs, class, and strings
    python usb_hid.py --device 3             # device 3's reports, with the time between them
    python usb_hid.py --device 3 --changes   # ...only the reports where something changed

A report is the few bytes a HID device sends each time something happens
(a key goes down or up, the mouse moves). Turning keyboard reports into
text is up to you: the HID Usage Tables say which number is which key.

Reads pcapng files with link type 249 (USBPCAP), what Wireshark and
USBPcapCMD save on Windows.
"""

import argparse
import os
import struct
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "bench-pc-usb.pcapng")
CLASSES = {0x03: "HID", 0x08: "Mass Storage", 0x09: "Hub", 0x02: "CDC", 0x0A: "CDC Data", 0xFF: "Vendor"}
HID_PROTOCOLS = {0: "none", 1: "keyboard", 2: "mouse"}


def read_pcapng(path):
    """Yield (timestamp_seconds, packet_bytes). Assumes microsecond timestamps."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    while pos + 12 <= len(data):
        btype, blen = struct.unpack_from("<II", data, pos)
        if btype == 6:
            _, hi, lo, cap, _ = struct.unpack_from("<IIIII", data, pos + 8)
            yield ((hi << 32) | lo) / 1e6, data[pos + 28:pos + 28 + cap]
        pos += blen


def parse(pkt):
    """Split a USBPcap packet into its header fields and data."""
    hdr_len, irp, status, function, info, bus, device, endpoint, transfer, length = \
        struct.unpack_from("<HQIHBHHBBI", pkt, 0)
    return {"irp": irp, "device": device, "endpoint": endpoint, "transfer": transfer,
            "from_device": bool(info & 1), "stage": pkt[27] if hdr_len >= 28 else None,
            "data": pkt[hdr_len:hdr_len + length]}


def devices(packets):
    setups = {}
    info = defaultdict(dict)
    for _, pkt in packets:
        p = parse(pkt)
        if p["transfer"] != 2:
            continue
        if not p["from_device"] and p["stage"] == 0 and len(p["data"]) == 8:
            setups[p["irp"]] = p["data"]
        elif p["from_device"] and p["irp"] in setups and p["data"]:
            setup, d = setups.pop(p["irp"]), p["data"]
            if setup[1] != 6:
                continue
            dtype, index = setup[3], setup[2]
            dev = info[p["device"]]
            if dtype == 1 and len(d) >= 18:
                dev["vid"], dev["pid"] = struct.unpack_from("<HH", d, 8)
                dev["string_index"] = {d[14]: "manufacturer", d[15]: "product", d[16]: "serial"}
            elif dtype == 2 and len(d) > 9:
                i = 0
                while i + 2 <= len(d):
                    if d[i + 1] == 4:
                        dev["class"] = CLASSES.get(d[i + 5], f"0x{d[i + 5]:02x}")
                        dev["subclass"], dev["protocol"] = d[i + 6], d[i + 7]
                    i += d[i] or len(d)
            elif dtype == 3 and index:
                name = dev.get("string_index", {}).get(index, f"string {index}")
                dev[name] = d[2:].decode("utf-16-le", "replace")
            elif dtype == 0x22:
                dev["report_descriptor"] = len(d)
    return info


def main():
    ap = argparse.ArgumentParser(description="List USB devices and HID reports in a USBPcap capture.")
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--devices", action="store_true", help="List the devices and what their descriptors say.")
    ap.add_argument("--device", type=int, help="Show this device's interrupt reports.")
    ap.add_argument("--changes", action="store_true", help="Skip reports identical to the previous one.")
    a = ap.parse_args()

    packets = list(read_pcapng(a.file))
    t0 = packets[0][0]

    if a.devices or a.device is None:
        first_seen = {}
        for ts, pkt in packets:
            first_seen.setdefault(parse(pkt)["device"], ts - t0)
        for dev, d in sorted(devices(packets).items()):
            proto = HID_PROTOCOLS.get(d.get("protocol"), d.get("protocol")) if d.get("class") == "HID" else ""
            print(f"device {dev}: first seen {first_seen[dev]:.3f} s  VID 0x{d.get('vid', 0):04x}  "
                  f"PID 0x{d.get('pid', 0):04x}  class {d.get('class', '?')} {proto}")
            for k in ("manufacturer", "product", "serial"):
                if k in d:
                    print(f"    {k:<13} {d[k]}")
            if "report_descriptor" in d:
                print(f"    report descriptor: {d['report_descriptor']} bytes (captured)")
        if a.device is None:
            print("\nUse --device N to see a device's reports.")
        return

    last_t, last_data = None, None
    print("    time     since last   data")
    for ts, pkt in packets:
        p = parse(pkt)
        if p["device"] != a.device or p["transfer"] != 1 or not p["from_device"] or not p["data"]:
            continue
        if a.changes and p["data"] == last_data:
            continue
        t = ts - t0
        gap = f"{(t - last_t) * 1000:8.1f} ms" if last_t is not None else "         -"
        print(f"{t:10.3f}  {gap}   {' '.join(f'{b:02x}' for b in p['data'])}")
        last_t, last_data = t, p["data"]


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
