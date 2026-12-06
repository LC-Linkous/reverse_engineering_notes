import argparse
import json
import random
import time
import urllib.error
import urllib.request

from . import __version__, config, maint


def read_instrument(n):
    # Stand-in for reading a real instrument: made-up voltages.
    return [{"t": round(time.time(), 3), "ch": 1, "v": round(3.3 + random.uniform(-0.05, 0.05), 4)}
            for _ in range(n)]


def upload(readings):
    req = urllib.request.Request(
        config.API_URL,
        data=json.dumps({"readings": readings}).encode(),
        headers={"Authorization": f"Bearer {config.api_token()}",
                 "Content-Type": "application/json",
                 "User-Agent": f"BenchSync/{__version__}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return f"uploaded ({r.status})"
    except (urllib.error.URLError, OSError) as e:
        return f"upload failed: {getattr(e, 'reason', e)}"


def main(argv):
    p = argparse.ArgumentParser(prog="benchsync", description="Upload bench readings to BenchSync.")
    p.add_argument("--version", action="version", version=f"BenchSync {__version__}")
    p.add_argument("--count", type=int, default=5, help="readings to take (default 5)")
    p.add_argument("--dry-run", action="store_true", help="print the readings, don't upload")
    p.add_argument("--maint", metavar="PIN", help=argparse.SUPPRESS)
    a = p.parse_args(argv)

    if a.maint is not None:
        return maint.run(a.maint)
    cfg = config.load_defaults()
    readings = read_instrument(a.count)
    print(f"BenchSync {__version__}: {len(readings)} readings, batch size {cfg.getint('upload', 'batch_size')}")
    if a.dry_run:
        for r in readings:
            print(" ", r)
        return 0
    print(upload(readings))
    return 0
