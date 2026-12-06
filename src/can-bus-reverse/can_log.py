"""
can_log.py: small tools for reverse engineering a candump log, in plain Python.

    python can_log.py summary                     every ID: count, rate, length, and how each byte behaves
    python can_log.py show 0C9 --from 5 --to 7    an ID's frames in a time window (seconds from the start)
    python can_log.py changes 3B4                 only the frames where an ID's data changed
    python can_log.py compare 2F1 20-24 26-30     which bytes differ between two time windows
    python can_log.py plot 1A0 0:2                plot bytes 0-1 as one big-endian number (needs matplotlib)
    python can_log.py plot 4F0 0:4 --little       ...or little-endian

The log is drive.log unless you pass --log. Times are seconds from the
first frame. Byte numbers start at 0; "0:2" means bytes 0 and 1.
"""

import argparse
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LINE = re.compile(r"\((\d+\.\d+)\)\s+\S+\s+([0-9A-Fa-f]+)#([0-9A-Fa-f]*)")


def load(path):
    frames, t0 = [], None
    for line in open(path):
        m = LINE.match(line)
        if not m:
            continue
        t = float(m[1])
        t0 = t if t0 is None else t0
        frames.append((t - t0, int(m[2], 16), bytes.fromhex(m[3])))
    return frames


def by_id(frames):
    out = defaultdict(list)
    for t, cid, data in frames:
        out[cid].append((t, data))
    return out


def describe_byte(values):
    """const XX: never changes. count XX-YY: steps up by 1 every frame and
    wraps (a rolling counter). Otherwise: how many values, and their range."""
    distinct = sorted(set(values))
    if len(distinct) == 1:
        return f"const {distinct[0]:02X}"
    lo, hi = distinct[0], distinct[-1]
    period = hi - lo + 1
    steps = [(b - a) % 256 for a, b in zip(values, values[1:])]
    if len(distinct) >= 8 and all(s == 1 or (a == hi and b == lo)
                                  for s, a, b in zip(steps, values, values[1:])):
        return f"count {lo:02X}-{hi:02X}"
    return f"{len(distinct)} v {lo:02X}-{hi:02X}"


def cmd_summary(frames):
    ids = by_id(frames)
    span = frames[-1][0] - frames[0][0]
    print(f"{len(frames)} frames, {len(ids)} IDs, {span:.1f} s\n")
    print(f"{'ID':<4} {'count':>6} {'rate':>8} len  bytes (const = never changes, count = rolling counter, v = values)")
    for cid in sorted(ids):
        rows = ids[cid]
        dlc = max(len(d) for _, d in rows)
        cols = [describe_byte([d[i] for _, d in rows if len(d) > i]) for i in range(dlc)]
        rate = f"{len(rows) / span:6.1f}Hz" if len(rows) >= span / 2 else "   event"
        print(f"{cid:03X}  {len(rows):6d} {rate:>8} {dlc:3d}  " + " | ".join(f"{c:<11}" for c in cols))


def window(rows, a, b):
    return [(t, d) for t, d in rows if a <= t < b]


def cmd_show(frames, cid, a, b, every):
    rows = window(by_id(frames)[cid], a, b)
    for i, (t, d) in enumerate(rows):
        if i % every == 0:
            print(f"{t:9.3f}  {d.hex(' ').upper()}")


def cmd_changes(frames, cid):
    prev = None
    for t, d in by_id(frames)[cid]:
        if d != prev:
            marks = "" if prev is None else "  " + " ".join("^^" if i < len(prev) and prev[i] != b else "  "
                                                             for i, b in enumerate(d))
            print(f"{t:9.3f}  {d.hex(' ').upper()}{marks}")
            prev = d


def cmd_compare(frames, cid, w1, w2):
    rows = by_id(frames)[cid]
    (a1, b1), (a2, b2) = w1, w2
    r1, r2 = window(rows, a1, b1), window(rows, a2, b2)
    if not r1 or not r2:
        raise SystemExit("one of the windows has no frames for that ID")
    dlc = max(len(d) for _, d in rows)
    print(f"ID {cid:X}: {len(r1)} frames in {a1}-{b1} s, {len(r2)} frames in {a2}-{b2} s\n")
    for i in range(dlc):
        v1 = sorted({d[i] for _, d in r1 if len(d) > i})
        v2 = sorted({d[i] for _, d in r2 if len(d) > i})
        flag = "  <- differs" if v1 != v2 else ""
        fmt = lambda v: " ".join(f"{x:02X}" for x in v[:6]) + (" ..." if len(v) > 6 else "")
        print(f"  byte {i}: {fmt(v1):<22} | {fmt(v2):<22}{flag}")


def cmd_plot(frames, cid, span, little, out):
    lo, hi = (int(x) for x in span.split(":"))
    rows = by_id(frames)[cid]
    ts = [t for t, d in rows]
    vals = [int.from_bytes(d[lo:hi], "little" if little else "big") for t, d in rows]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 3.5))
    ax.plot(ts, vals, linewidth=0.8)
    ax.set_xlabel("time (s)")
    ax.set_ylabel(f"bytes {lo}-{hi - 1} ({'little' if little else 'big'}-endian)")
    ax.set_title(f"ID {cid:X}")
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print(f"Wrote {out}")


def main():
    ap = argparse.ArgumentParser(description="Small tools for reverse engineering a candump log.")
    ap.add_argument("--log", default=os.path.join(HERE, "drive.log"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("summary")
    p = sub.add_parser("show"); p.add_argument("id"); p.add_argument("--from", dest="a", type=float, default=0)
    p.add_argument("--to", dest="b", type=float, default=1e9); p.add_argument("--every", type=int, default=1)
    p = sub.add_parser("changes"); p.add_argument("id")
    p = sub.add_parser("compare"); p.add_argument("id"); p.add_argument("window1"); p.add_argument("window2")
    p = sub.add_parser("plot"); p.add_argument("id"); p.add_argument("bytes", help="e.g. 0:2")
    p.add_argument("--little", action="store_true"); p.add_argument("-o", "--output", default="plot.png")
    a = ap.parse_args()
    frames = load(a.log)
    cid = int(a.id, 16) if hasattr(a, "id") else None
    if a.cmd == "summary":
        cmd_summary(frames)
    elif a.cmd == "show":
        cmd_show(frames, cid, a.a, a.b, a.every)
    elif a.cmd == "changes":
        cmd_changes(frames, cid)
    elif a.cmd == "compare":
        w = lambda s: tuple(float(x) for x in s.split("-"))
        cmd_compare(frames, cid, w(a.window1), w(a.window2))
    elif a.cmd == "plot":
        cmd_plot(frames, cid, a.bytes, a.little, a.output)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        raise SystemExit(0)
