"""
Generate capture.pcap: one BenchLink session between a bench sensor and a
data collector, written as an ordinary TCP conversation that Wireshark
opens like any other capture.

The session includes three things for students to find:
  * a freezer probe whose temperature is negative (signed field)
  * a reading with a bad checksum that the collector rejects (NAK) and the
    device resends with the same sequence number
  * one TCP segment that carries two readings back to back

Change --seed, --device, or --rounds to make a fresh capture for an
assignment; the answers in SPEC.md describe the format, not the values.

    python make_capture.py                      # writes ../capture.pcap
    python make_capture.py --seed 7 --device LAB-B2 -o variant.pcap
"""

import argparse
import datetime as dt
import os
import random

from scapy.all import IP, TCP, Ether, wrpcap

import protocol as bl

DEVICE_IP, COLLECTOR_IP = "192.168.50.23", "192.168.50.10"
DEVICE_MAC, COLLECTOR_MAC = "02:00:5e:10:00:23", "02:00:5e:10:00:10"
START = dt.datetime(2026, 11, 20, 14, 3, 0, tzinfo=dt.timezone.utc).timestamp()


class Session:
    """Tracks TCP sequence numbers and timestamps for one conversation."""

    def __init__(self, rng):
        self.rng = rng
        self.t = START
        self.sport = rng.randint(49152, 65535)
        self.seq = {"dev": rng.getrandbits(32), "col": rng.getrandbits(32)}
        self.pkts = []

    def _pkt(self, side, flags, data=b""):
        if side == "dev":
            src, dst, smac, dmac, sp, dp, me, peer = (DEVICE_IP, COLLECTOR_IP, DEVICE_MAC, COLLECTOR_MAC,
                                                      self.sport, bl.PORT, "dev", "col")
        else:
            src, dst, smac, dmac, sp, dp, me, peer = (COLLECTOR_IP, DEVICE_IP, COLLECTOR_MAC, DEVICE_MAC,
                                                      bl.PORT, self.sport, "col", "dev")
        p = (Ether(src=smac, dst=dmac) / IP(src=src, dst=dst, ttl=64) /
             TCP(sport=sp, dport=dp, flags=flags, seq=self.seq[me],
                 ack=self.seq[peer] if "A" in flags else 0, window=64240))
        if data:
            p = p / data
        p.time = self.t
        self.pkts.append(p)
        self.seq[me] = (self.seq[me] + len(data) + (1 if ("S" in flags or "F" in flags) else 0)) % 2**32

    def wait(self, seconds):
        self.t += seconds

    def handshake(self):
        self._pkt("dev", "S"); self.wait(0.0004)
        self._pkt("col", "SA"); self.wait(0.0002)
        self._pkt("dev", "A"); self.wait(0.002)

    def send(self, side, data):
        """A data segment, then the peer's ACK a moment later."""
        self._pkt(side, "PA", data)
        self.wait(self.rng.uniform(0.0003, 0.0009))
        self._pkt("col" if side == "dev" else "dev", "A")
        self.wait(self.rng.uniform(0.001, 0.004))

    def close(self):
        self._pkt("dev", "FA"); self.wait(0.0003)
        self._pkt("col", "FA"); self.wait(0.0002)
        self._pkt("dev", "A")


def build(seed, device_id, rounds):
    rng = random.Random(seed)
    s = Session(rng)
    dseq, cseq = 1, 1  # BenchLink sequence numbers, one counter per direction

    s.handshake()
    s.send("dev", bl.frame(bl.MSG_HELLO, dseq, bl.hello(device_id, 2, 3))); dseq += 1
    s.send("col", bl.frame(bl.MSG_WELCOME, cseq, bl.welcome(rng.getrandbits(32)))); cseq += 1
    interval = 5
    s.send("col", bl.frame(bl.MSG_CONFIG, cseq, bl.config(interval)))
    s.send("dev", bl.frame(bl.MSG_ACK, dseq, bl.ack(cseq))); dseq += 1; cseq += 1

    room, freezer, batt = 21.4, -18.2, 3312
    corrupt_round, combined_round = 3, 5
    for r in range(rounds):
        s.wait(interval + rng.uniform(-0.05, 0.05))
        room += rng.uniform(-0.15, 0.2)
        freezer += rng.uniform(-0.3, 0.3)
        batt -= rng.choice((0, 1, 1, 2))
        readings = [
            (dseq, bl.reading(1, room, rng.uniform(38, 44), batt)),
            (dseq + 1, bl.reading(2, freezer, rng.uniform(55, 70), batt)),
        ]
        dseq += 2

        if r == combined_round:
            # Both readings leave in one TCP segment; the collector ACKs both.
            s.send("dev", b"".join(bl.frame(bl.MSG_READING, q, p) for q, p in readings))
            for q, _ in readings:
                s.send("col", bl.frame(bl.MSG_ACK, cseq, bl.ack(q))); cseq += 1
            continue

        for i, (q, p) in enumerate(readings):
            if r == corrupt_round and i == 0:
                # Bad checksum: NAK, then the device resends the same frame.
                s.send("dev", bl.frame(bl.MSG_READING, q, p, corrupt=True))
                s.send("col", bl.frame(bl.MSG_NAK, cseq, bl.ack(q))); cseq += 1
                s.wait(0.05)
            s.send("dev", bl.frame(bl.MSG_READING, q, p))
            s.send("col", bl.frame(bl.MSG_ACK, cseq, bl.ack(q))); cseq += 1

    s.wait(0.5)
    s.send("dev", bl.frame(bl.MSG_BYE, dseq)); dseq += 1
    s.send("col", bl.frame(bl.MSG_ACK, cseq, bl.ack(dseq - 1)))
    s.close()
    return s.pkts


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Generate a BenchLink capture.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "capture.pcap"),
                    help="Output pcap. Default: ../capture.pcap")
    ap.add_argument("--seed", type=int, default=2026, help="Random seed. Default: 2026.")
    ap.add_argument("--device", default="BENCH-07", help="Device id in the HELLO. Default: BENCH-07.")
    ap.add_argument("--rounds", type=int, default=10, help="Reading rounds (two readings each). Default: 10.")
    args = ap.parse_args()
    if args.rounds < 6:
        ap.error("--rounds must be at least 6 so the NAK and combined-segment rounds are included")
    pkts = build(args.seed, args.device, args.rounds)
    wrpcap(args.output, pkts)
    print(f"Wrote {len(pkts)} packets to {os.path.normpath(args.output)}")


if __name__ == "__main__":
    main()
