"""
Reference decoder: reassemble each direction of the TCP conversation and
split it into BenchLink frames using the length field.

    python decode.py                 # decodes ../capture.pcap
    python decode.py variant.pcap

Reassembling first, rather than decoding segment by segment, is what makes
the segment with two readings in it come out right.
"""

import argparse
import os
import sys

from scapy.all import IP, TCP, rdpcap

import protocol as bl

HERE = os.path.dirname(os.path.abspath(__file__))


def streams(path):
    """Return {direction: bytes}, payloads ordered by TCP sequence number."""
    parts = {}
    for p in rdpcap(path):
        if IP in p and TCP in p and bytes(p[TCP].payload):
            key = (p[IP].src, p[TCP].sport, p[IP].dst, p[TCP].dport)
            parts.setdefault(key, {})[p[TCP].seq] = bytes(p[TCP].payload)
    return {k: b"".join(v[s] for s in sorted(v)) for k, v in parts.items()}


def main():
    ap = argparse.ArgumentParser(description="Decode a BenchLink capture.")
    ap.add_argument("pcap", nargs="?", default=os.path.join(HERE, "..", "capture.pcap"))
    args = ap.parse_args()

    for (src, sport, dst, dport), data in streams(args.pcap).items():
        role = "collector -> device" if sport == bl.PORT else "device -> collector"
        print(f"== {src}:{sport} -> {dst}:{dport}  ({role}, {len(data)} bytes)")
        try:
            for off, mtype, seq, payload, ok in bl.parse_frames(data):
                name = bl.NAMES.get(mtype, f"0x{mtype:02X}")
                flag = "" if ok else "  [BAD CHECKSUM]"
                print(f"  @{off:<5} seq={seq:<3} {name:<8} {bl.describe(mtype, payload)}{flag}")
        except ValueError as e:
            sys.exit(f"  {e}")
        print()


if __name__ == "__main__":
    main()
