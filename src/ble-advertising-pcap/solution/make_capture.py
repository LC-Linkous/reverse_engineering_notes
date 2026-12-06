"""
Build ../lab-walk.pcapng: one minute of Bluetooth Low Energy advertising,
captured with a BLE sniffer (an nRF52840 dongle) while walking from the lab
door to the bench. Plain Python, no packages needed.

Link type 256 (LINKTYPE_BLUETOOTH_LE_LL_WITH_PHDR): each packet has a
10-byte radio header (channel, signal strength, flags) and then the
link-layer packet: access address, PDU header, payload, CRC.

The devices (all made up; 0xFFFF is the company ID the Bluetooth SIG
reserves for testing, so nothing here claims to be a real product):

  door beacon   iBeacon format, non-connectable, every 1 s; near the door
  room tag      Eddystone-URL, non-connectable, every 0.5 s; halfway along
  BenchFit band connectable, name + appearance + live steps/heart rate in
                manufacturer data, every 1 s; on the walker's wrist
  BenchLock     connectable, 128-bit service UUID; its scan response has the
                name and the lock state; at the bench. Unlocked at 41 s,
                locked again at 52 s.
  a phone       resolvable private address that changes every 15 s, but the
                same manufacturer data every time; scans the lock

    python make_capture.py
"""

import datetime as dt
import os
import random
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "lab-walk.pcapng")
START = dt.datetime(2025, 11, 21, 10, 14, 0, tzinfo=dt.timezone.utc).timestamp()
DURATION = 60.0
ADV_AA = 0x8E89BED6
LINKTYPE_BLUETOOTH_LE_LL_WITH_PHDR = 256

ADV_IND, ADV_NONCONN_IND, SCAN_REQ, SCAN_RSP = 0, 2, 3, 4
TEST_COMPANY = 0xFFFF
APPLE = 0x004C        # iBeacon is Apple's format; many other vendors' beacons use it too

rng = random.Random(214)


# --- BLE pieces -------------------------------------------------------------

def crc24(pdu, init=0x555555):
    def rev8(a):
        return int(f"{a:08b}"[::-1], 2)
    state = rev8(init & 0xFF) | rev8((init >> 8) & 0xFF) << 8 | rev8((init >> 16) & 0xFF) << 16
    for byte in pdu:
        for _ in range(8):
            bit = (state ^ byte) & 1
            byte >>= 1
            state >>= 1
            if bit:
                state |= 1 << 23
                state ^= 0x5A6000
    return struct.pack("<I", state)[:3]


def addr(s):
    return bytes.fromhex(s.replace(":", ""))[::-1]       # little-endian on air


def ad(ad_type, data):
    return bytes([len(data) + 1, ad_type]) + data


FLAGS = ad(0x01, b"\x06")                                 # LE General Discoverable, BR/EDR not supported


def ll_packet(pdu_type, tx_random, payload, rx_random=False):
    hdr = bytes([pdu_type | (0x40 if tx_random else 0) | (0x80 if rx_random else 0), len(payload)])
    pdu = hdr + payload
    return struct.pack("<I", ADV_AA) + pdu + crc24(pdu)


def rf_header(channel, rssi):
    rf_index = {37: 0, 38: 12, 39: 39}[channel]
    flags = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0400 | 0x0800   # dewhitened, signal+noise valid, AA valid, CRC checked+valid
    return struct.pack("<BbbBIH", rf_index, rssi, -98, 0, ADV_AA, flags)


# --- the devices ------------------------------------------------------------

def rssi(near_at, spread, best=-42, worst=-92):
    def f(t):
        d = abs(t - near_at) / spread
        return max(worst, min(-30, round(best - 38 * min(d, 1.3) + rng.gauss(0, 2.5))))
    return f


DOOR = "C4:7D:A2:19:5E:03"
ROOM = "D9:44:0B:7E:21:C8"
BAND = "F3:1A:6C:90:7A:2C"
LOCK = "E2:58:B1:04:3D:F7"
PHONE_RPAS = ["5B:21:7C:9E:04:B3", "4E:93:0A:D1:6F:28", "71:C6:58:2B:E0:9D", "62:0F:B4:37:8A:51"]
PHONE_TOKEN = bytes.fromhex("42530107e3a95c1d")          # "BS", version, flags, 4-byte account token


def door_beacon(t):
    uuid = bytes.fromhex("8f3b2a10c6e44d8fa4e7b3f1d5c2e214")
    data = FLAGS + ad(0xFF, struct.pack("<H", APPLE) + b"\x02\x15" + uuid + struct.pack(">HHb", 214, 1, -59))
    return ll_packet(ADV_NONCONN_IND, True, addr(DOOR) + data)


def room_tag(t):
    # Eddystone-URL: frame 0x10, TX power at 0 m, scheme 0x03 (https://), "example", 0x01 (".org/"), "rm214"
    frame = b"\x10" + struct.pack("b", -20) + b"\x03" + b"example" + b"\x01" + b"rm214"
    data = FLAGS + ad(0x03, struct.pack("<H", 0xFEAA)) + ad(0x16, struct.pack("<H", 0xFEAA) + frame)
    return ll_packet(ADV_NONCONN_IND, True, addr(ROOM) + data)


def band(t):
    steps = 4180 + int(t * 1.7)
    hr = 74 + int(8 * min(t, 40) / 40) + rng.choice([-1, 0, 0, 1])
    mfr = struct.pack("<HBHBB", TEST_COMPANY, 0x01, steps, hr, 63)
    data = FLAGS + ad(0x09, b"BenchFit 7A2C") + ad(0x19, struct.pack("<H", 0x00C1)) + ad(0xFF, mfr)
    return ll_packet(ADV_IND, True, addr(BAND) + data)


LOCK_SERVICE = bytes.fromhex("6e400001b5a3f393e0a9e50e24dc0b1c")[::-1]   # 128-bit UUIDs go little-endian too
def lock_adv(t):
    return ll_packet(ADV_IND, True, addr(LOCK) + FLAGS + ad(0x07, LOCK_SERVICE))


def lock_state(t):
    return 0x00 if 41.0 <= t < 52.0 else 0x01


def lock_scan_rsp(t):
    # "BL", firmware 1.3, lock state (1 = locked), battery %
    mfr = struct.pack("<H", TEST_COMPANY) + bytes([0x42, 0x4C, 0x13, lock_state(t), 87])
    return ll_packet(SCAN_RSP, True, addr(LOCK) + ad(0x09, b"BenchLock Front") + ad(0xFF, mfr))


def phone_rpa(t):
    return PHONE_RPAS[min(int(t // 15), 3)]


def phone_adv(t):
    data = FLAGS + ad(0x0A, struct.pack("b", 8)) + ad(0xFF, struct.pack("<H", TEST_COMPANY) + PHONE_TOKEN)
    return ll_packet(ADV_IND, True, addr(phone_rpa(t)) + data)


def phone_scan_req(t):
    return ll_packet(SCAN_REQ, True, addr(phone_rpa(t)) + addr(LOCK), rx_random=True)


# --- schedule ---------------------------------------------------------------

def events():
    out = []
    chan_cycle = [37, 38, 39]

    def periodic(interval, first, make, power):
        t, k = first, rng.randrange(3)
        while t < DURATION:
            out.append((t, chan_cycle[k % 3], power(t), make(t)))
            k += 1
            t += interval + rng.uniform(0, 0.010)              # advDelay: 0-10 ms of random extra

    periodic(1.0, 0.137, door_beacon, rssi(0, 30))
    periodic(0.5, 0.311, room_tag, rssi(28, 14))
    periodic(1.0, 0.582, band, lambda t: round(-41 + rng.gauss(0, 2)))
    lock_power = rssi(60, 40)
    phone_power = rssi(60, 45, best=-50)
    periodic(0.3, 0.044, lock_adv, lock_power)
    periodic(0.2, 0.093, phone_adv, phone_power)

    # The phone's app checks the lock now and then: a scan request, and the
    # lock's scan response 150 us later on the same channel.
    for t0 in [3.2, 9.9, 18.4, 27.0, 33.5, 39.8, 41.3, 44.9, 49.6, 52.4, 55.1, 58.7]:
        ch = rng.choice(chan_cycle)
        p = phone_power(t0)
        out.append((t0, ch, p, phone_scan_req(t0)))
        out.append((t0 + 0.000150 + 0.000176, ch, lock_power(t0), lock_scan_rsp(t0)))
    out.sort(key=lambda e: e[0])
    return out


# --- pcapng -----------------------------------------------------------------

def pad4(b):
    return b + b"\x00" * (-len(b) % 4)


def opt(code, value):
    value = value.encode() if isinstance(value, str) else value
    return struct.pack("<HH", code, len(value)) + pad4(value)


def block(btype, body):
    n = 12 + len(body)
    return struct.pack("<II", btype, n) + body + struct.pack("<I", n)


def main():
    shb = struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1) + opt(2, "nRF52840 Dongle") + opt(3, "Windows 11 Pro 24H2") \
        + opt(4, "Wireshark 4.4.2 with nRF Sniffer for Bluetooth LE 4.1.1") \
        + opt(1, "Walk from the lab door to bench 3, sniffer in hand. Advertising channels only.") + opt(0, b"")
    idb = struct.pack("<HHI", LINKTYPE_BLUETOOTH_LE_LL_WITH_PHDR, 0, 0) + opt(2, "COM5-4.4") \
        + opt(3, "nRF Sniffer for Bluetooth LE") + opt(9, b"\x06") + opt(0, b"")
    blocks = [block(0x0A0D0D0A, shb), block(0x00000001, idb)]
    for t, ch, power, ll in events():
        ts = int((START + t) * 1_000_000)
        data = rf_header(ch, power) + ll
        epb = struct.pack("<IIIII", 0, ts >> 32, ts & 0xFFFFFFFF, len(data), len(data)) + pad4(data)
        blocks.append(block(0x00000006, epb))
    with open(OUT, "wb") as f:
        f.write(b"".join(blocks))
    print(f"Wrote {os.path.normpath(OUT)}: {len(blocks) - 2} packets")


if __name__ == "__main__":
    main()
