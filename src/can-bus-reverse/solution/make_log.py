"""
Generate drive.log: about 60 seconds of a (made-up) vehicle's CAN bus,
recorded at the OBD-II port with `candump -l`, during the short drive
described in ../drive_notes.txt.

Signals (all made up; see benchbus.dbc for the full layout):
  0x0C9  50 Hz  engine: RPM (0.25 rpm/bit, big-endian), throttle %, counter, checksum
  0x1A0  50 Hz  speed (0.01 km/h/bit, big-endian), gear, brake
  0x2F1  10 Hz  turn signals / hazards (requested), headlights
  0x3B4   5 Hz  doors open (bit per door), lock state
  0x3E9  event  lock / unlock command (sent 3 times per press), source
  0x4F0   1 Hz  odometer (0.1 km/bit, little-endian), fuel %
  0x5A0   2 Hz  cabin and outside temperature (deg C + 40)
  0x100, 0x260  never change (distractors)
  0x6F1   1 Hz  heartbeat counter
  0x7DF / 0x7E8  1 Hz  OBD-II request for RPM (mode 01, PID 0C) and the reply

    python make_log.py
"""

import datetime as dt
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "drive.log")
START = dt.datetime(2025, 11, 21, 16, 2, 10, tzinfo=dt.timezone.utc).timestamp()
END = 60.0
rng = random.Random(1730)

GEARS = {"P": 0, "R": 1, "N": 2, "D": 3}


# --- the drive, as a function of time ------------------------------------------

def state(t):
    s = {}
    s["engine_on"] = 6.0 <= t < 58.0
    # RPM: cranking at 6 s, idle ~780, rises with speed, back to idle when stopped
    speed = state_speed(t)
    s["speed"] = speed
    if not s["engine_on"]:
        rpm = 0.0
    elif t < 6.8:
        rpm = 250 + 1600 * (t - 6.0)       # crank and flare
    elif t < 8.0:
        rpm = 1530 - 600 * (t - 6.8)        # settle
    else:
        rpm = 780 + speed * 38
        if 12.0 <= t < 20.0:
            rpm += 450                      # accelerating
    s["rpm"] = max(0.0, rpm)
    s["throttle"] = 0 if not s["engine_on"] else (34 if 12 <= t < 20 else (12 if 20 <= t < 35 else 0))
    s["gear"] = "D" if 10.0 <= t < 50.0 else "P"
    s["brake"] = (35.0 <= t < 42.5) or (8.5 <= t < 12.0) or (49.0 <= t < 50.5)
    s["left"] = 25.0 <= t < 31.0
    s["right"] = False
    s["hazard"] = 44.0 <= t < 48.0
    s["headlights"] = 1 if 6.5 <= t < 58.5 else 0
    doors = 0
    if 1.0 <= t < 3.2:
        doors |= 0x01                       # driver door
    if 53.0 <= t < 55.0:
        doors |= 0x02                       # passenger door
    s["doors"] = doors
    s["locked"] = 4.0 <= t < 52.0
    s["odometer"] = 18342.6 + odo_km(t)
    s["fuel"] = 63
    s["cabin"] = 19 + min(3, t / 20)
    s["outside"] = -4
    return s


def odo_km(t):
    # integrate speed: km = sum(km/h * dt / 3600)
    steps = int(t * 10)
    return sum(state_speed(i / 10) for i in range(steps)) / 10 / 3600


def state_speed(t):
    if 12.0 <= t < 20.0:
        return 50.0 * (t - 12.0) / 8.0
    if 20.0 <= t < 35.0:
        return 50.0 + 1.2 * math.sin((t - 20) / 2.5)
    if 35.0 <= t < 42.0:
        return max(0.0, 50.0 * (1 - (t - 35.0) / 7.0))
    return 0.0


# --- frames --------------------------------------------------------------------

counters = {}


def checksum(can_id, data):
    return (sum(data) + (can_id & 0xFF)) & 0xFF


def engine(s):
    c = counters.get(0x0C9, 0)
    counters[0x0C9] = (c + 1) % 16
    raw = int(round(s["rpm"] / 0.25)) if s["rpm"] else 0
    raw = max(0, min(0xFFFF, raw + (rng.randint(-6, 6) if s["engine_on"] and s["rpm"] > 600 else 0)))
    d = [raw >> 8, raw & 0xFF, s["throttle"], 0x00, 0x00, 0x00, c]
    return d + [checksum(0x0C9, d)]


def speed(s):
    raw = int(round(s["speed"] / 0.01))
    return [raw >> 8, raw & 0xFF, GEARS[s["gear"]], 1 if s["brake"] else 0, 0, 0, 0, 0]


def lights(s):
    b0 = (1 if s["left"] else 0) | (2 if s["right"] else 0) | (4 if s["hazard"] else 0)
    return [b0, s["headlights"], 0, 0]


def doors(s):
    return [s["doors"], 0x0F if s["locked"] else 0x00, 0, 0]


def odometer(s):
    raw = int(round(s["odometer"] * 10))
    return list(raw.to_bytes(4, "little")) + [s["fuel"], 0, 0, 0]


def temps(s):
    return [int(round(s["cabin"])) + 40, s["outside"] + 40, 0, 0, 0, 0, 0, 0]


PERIODIC = [  # id, period (s), first offset, builder
    (0x0C9, 0.02, 0.003, engine),
    (0x1A0, 0.02, 0.011, speed),
    (0x2F1, 0.1, 0.027, lights),
    (0x3B4, 0.2, 0.041, doors),
    (0x4F0, 1.0, 0.163, odometer),
    (0x5A0, 0.5, 0.072, temps),
    (0x100, 0.05, 0.019, lambda s: [0x00, 0x00, 0x7D, 0x00, 0x00, 0x00, 0x00, 0x00]),
    (0x260, 0.1, 0.055, lambda s: [0x12, 0x40, 0x00, 0x00, 0x0A, 0x00]),
]

LOCK_PRESSES = [(4.0, 0x01, 2), (52.0, 0x02, 1)]  # (time, 1 = lock / 2 = unlock, source: 1 = fob, 2 = interior button)


def main():
    frames = []
    for can_id, period, first, build in PERIODIC:
        t = first
        while t < END:
            frames.append((t + rng.uniform(-0.0004, 0.0004), can_id, build(state(t))))
            t += period
    hb = 0
    t = 0.5
    while t < END:
        frames.append((t, 0x6F1, [hb & 0xFF, 0x00]))
        hb += 1
        t += 1.0
    for t0, cmd, src in LOCK_PRESSES:
        for k in range(3):
            frames.append((t0 + 0.004 + k * 0.02, 0x3E9, [cmd, src, 0, 0]))
    # The logger's OBD-II scan tool asks for RPM once a second.
    t = 2.25
    while t < END:
        frames.append((t, 0x7DF, [0x02, 0x01, 0x0C, 0, 0, 0, 0, 0]))
        rpm = state(t)["rpm"]
        raw = int(round(rpm * 4))
        frames.append((t + 0.0021, 0x7E8, [0x04, 0x41, 0x0C, raw >> 8, raw & 0xFF, 0xAA, 0xAA, 0xAA]))
        t += 1.0

    frames.sort(key=lambda f: f[0])
    with open(OUT, "w", newline="\n") as f:
        for t, can_id, data in frames:
            f.write(f"({START + t:.6f}) can0 {can_id:03X}#{bytes(data).hex().upper()}\n")
    print(f"Wrote {os.path.normpath(OUT)}: {len(frames)} frames, {END:.0f} s")


if __name__ == "__main__":
    main()
