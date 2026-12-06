"""
Print the TCP payloads in a capture as hex, so you can compare messages side
by side while you work out the protocol.

    python explore_capture.py                  # every data segment, in order
    python explore_capture.py --stream client  # one direction, joined into a single byte stream
    python explore_capture.py --stream server

"client" is whichever side sent the first SYN; "server" is the other side.
This script only shows bytes. Turning them into fields is your job: start
with decode_segment() at the bottom.
"""

import argparse
import os

from scapy.all import IP, TCP, rdpcap

HERE = os.path.dirname(os.path.abspath(__file__))


def hexdump(data: bytes, indent: str = "    ") -> str:
    lines = []
    for off in range(0, len(data), 16):
        chunk = data[off:off + 16]
        hx = " ".join(f"{b:02x}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{indent}{off:04x}  {hx:<47}  {asc}")
    return "\n".join(lines)


def segments(path):
    """Yield (frame_no, rel_time, direction, payload) for TCP segments that carry data."""
    pkts = rdpcap(path)
    client = None
    t0 = float(pkts[0].time)
    for n, p in enumerate(pkts, start=1):
        if IP not in p or TCP not in p:
            continue
        ep = (p[IP].src, p[TCP].sport)
        if client is None and p[TCP].flags & 0x02 and not p[TCP].flags & 0x10:  # first SYN
            client = ep
        data = bytes(p[TCP].payload)
        if data:
            yield n, float(p.time) - t0, "client" if ep == client else "server", data


def main():
    ap = argparse.ArgumentParser(description="Hex view of the TCP payloads in a capture.")
    ap.add_argument("pcap", nargs="?", default=os.path.join(HERE, "capture.pcap"),
                    help="Capture file. Default: capture.pcap next to this script.")
    ap.add_argument("--stream", choices=("client", "server"),
                    help="Join one direction's payloads into a single stream instead of listing segments.")
    args = ap.parse_args()

    if args.stream:
        data = b"".join(d for _, _, side, d in segments(args.pcap) if side == args.stream)
        print(f"{args.stream} -> {len(data)} bytes total")
        print(hexdump(data))
        return

    for n, t, side, data in segments(args.pcap):
        arrow = "client -> server" if side == "client" else "server -> client"
        print(f"#{n:<4} {t:9.4f} s  {arrow}  {len(data)} bytes")
        print(hexdump(data))
        decoded = decode_segment(data)
        if decoded:
            print(f"    => {decoded}")
        print()


def decode_segment(data: bytes):
    """Your decoder goes here.

    Return a short string describing the message(s) in `data`, or None to
    print nothing. Build it up one field at a time as you work them out.
    """
    return None


if __name__ == "__main__":
    main()
