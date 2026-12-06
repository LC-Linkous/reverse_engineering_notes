"""
parse_bcap.py: a full reader for the .bcap format reversed in this demo.

    python solution/parse_bcap.py samples/capture_01.bcap
    python solution/parse_bcap.py samples/capture_05.bcap          # reports the bad CRC
    python solution/parse_bcap.py samples/capture_01.bcap --csv out.csv
    python solution/parse_bcap.py samples/capture_01.bcap --plot ch1.png   # needs matplotlib

The layout is documented in SPEC.md.
"""

import argparse
import datetime as dt
import struct
import zlib

UNIT_NAME = {0: "V", 1: "A", 2: "degC", 3: "raw"}
HEADER = struct.Struct("<4sHHHHIIQ16sI")      # 48 bytes
CHANNEL = struct.Struct("<6sHf")              # 12 bytes


def parse(data):
    if data[:4] != b"BCAP":
        raise ValueError("not a BCAP file")
    magic, version, flags, nch, _, rate, nsamp, start_us, dev, _ = HEADER.unpack_from(data, 0)
    off = HEADER.size
    channels = []
    for _ in range(nch):
        name, unit, scale = CHANNEL.unpack_from(data, off)
        channels.append((name.rstrip(b"\x00").decode(), UNIT_NAME.get(unit, unit), scale))
        off += CHANNEL.size
    rows = []
    row = struct.Struct("<" + "h" * nch)
    for _ in range(nsamp):
        raws = row.unpack_from(data, off)
        rows.append([r * c[2] for r, c in zip(raws, channels)])
        off += row.size
    stored_crc = struct.unpack_from("<I", data, off)[0]
    calc_crc = zlib.crc32(data[:off]) & 0xFFFFFFFF
    return {
        "version": version, "flags": flags, "rate": rate, "nsamp": nsamp,
        "device": dev.rstrip(b"\x00").decode(),
        "start": dt.datetime.fromtimestamp(start_us / 1e6, dt.timezone.utc),
        "channels": channels, "rows": rows,
        "crc_ok": stored_crc == calc_crc, "stored_crc": stored_crc, "calc_crc": calc_crc,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--csv")
    ap.add_argument("--plot")
    a = ap.parse_args()
    r = parse(open(a.file, "rb").read())
    cal = "calibrated" if r["flags"] & 1 else "not calibrated"
    evt = ", events" if r["flags"] & 2 else ""
    print(f"BCAP v{r['version']}  device {r['device']}  {r['rate']} Hz  "
          f"{r['nsamp']} samples  {len(r['channels'])} channels  ({cal}{evt})")
    print(f"start {r['start']:%Y-%m-%d %H:%M:%S} UTC")
    for name, unit, scale in r["channels"]:
        print(f"  {name:<6} unit {unit:<4} scale {scale:g}")
    print(f"CRC32 stored 0x{r['stored_crc']:08x}  calculated 0x{r['calc_crc']:08x}  "
          f"-> {'OK' if r['crc_ok'] else 'MISMATCH (file is corrupted)'}")
    print("first 3 rows:", [[round(v, 4) for v in row] for row in r["rows"][:3]])

    if a.csv:
        with open(a.csv, "w") as f:
            f.write(",".join(f"{n} ({u})" for n, u, _ in r["channels"]) + "\n")
            for row in r["rows"]:
                f.write(",".join(f"{v:g}" for v in row) + "\n")
        print(f"wrote {a.csv}")
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        t = [n / r["rate"] for n in range(r["nsamp"])]
        fig, ax = plt.subplots(figsize=(11, 4))
        for i, (name, unit, _) in enumerate(r["channels"]):
            ax.plot(t, [row[i] for row in r["rows"]], label=f"{name} ({unit})", linewidth=0.8)
        ax.set_xlabel("time (s)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(a.plot, dpi=110)
        print(f"wrote {a.plot}")


if __name__ == "__main__":
    main()
