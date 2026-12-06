"""
BenchLink: a made-up binary protocol for this demo.

A bench sensor (the "device") connects over TCP to a data collector and
streams readings. Everything here is the answer key; see SPEC.md for the
same thing in prose.

Frame layout (all multi-byte fields big-endian):

    offset  size  field
    0       2     magic       b"BL"
    2       1     version     0x01
    3       1     msg_type    see MSG_* below
    4       2     seq         per-direction counter, starts at 1
    6       2     length      payload length in bytes
    8       n     payload
    8+n     1     checksum    sum of every preceding byte of the frame, mod 256
"""

import struct

MAGIC = b"BL"
VERSION = 0x01
HEADER = struct.Struct(">2sBBHH")  # magic, version, type, seq, length
HEADER_LEN = HEADER.size          # 8
PORT = 50555

MSG_HELLO = 0x01    # device -> collector: device id, firmware version
MSG_WELCOME = 0x02  # collector -> device: session id
MSG_READING = 0x10  # device -> collector: one sensor reading
MSG_CONFIG = 0x20   # collector -> device: reporting interval
MSG_NAK = 0x7D      # collector -> device: frame rejected (bad checksum)
MSG_BYE = 0x7E      # either direction: closing
MSG_ACK = 0x7F      # either direction: frame accepted

NAMES = {
    MSG_HELLO: "HELLO", MSG_WELCOME: "WELCOME", MSG_READING: "READING",
    MSG_CONFIG: "CONFIG", MSG_NAK: "NAK", MSG_BYE: "BYE", MSG_ACK: "ACK",
}

READING = struct.Struct(">BhHH")  # sensor_id, temp (0.01 C, signed), humidity (0.01 %), battery (mV)


def checksum(data: bytes) -> int:
    return sum(data) & 0xFF


def frame(msg_type: int, seq: int, payload: bytes = b"", corrupt: bool = False) -> bytes:
    body = HEADER.pack(MAGIC, VERSION, msg_type, seq, len(payload)) + payload
    cs = checksum(body)
    if corrupt:
        cs ^= 0x5A
    return body + bytes([cs])


# --- payload builders -------------------------------------------------------

def hello(device_id: str, fw_major: int, fw_minor: int) -> bytes:
    raw = device_id.encode("ascii")
    return bytes([len(raw)]) + raw + bytes([fw_major, fw_minor])


def welcome(session_id: int) -> bytes:
    return struct.pack(">I", session_id)


def config(interval_s: int) -> bytes:
    return struct.pack(">H", interval_s)


def reading(sensor_id: int, temp_c: float, humidity_pct: float, battery_mv: int) -> bytes:
    return READING.pack(sensor_id, round(temp_c * 100), round(humidity_pct * 100), battery_mv)


def ack(acked_seq: int) -> bytes:
    return struct.pack(">H", acked_seq)


# --- parsing ----------------------------------------------------------------

def parse_frames(stream: bytes):
    """Split a reassembled byte stream into frames.

    Yields (offset, msg_type, seq, payload, checksum_ok). Uses the length
    field, so frames that share a TCP segment, or span two, come out right.
    """
    off = 0
    while off + HEADER_LEN + 1 <= len(stream):
        magic, ver, mtype, seq, length = HEADER.unpack_from(stream, off)
        if magic != MAGIC:
            raise ValueError(f"lost sync at offset {off}: {stream[off:off + 2]!r}")
        end = off + HEADER_LEN + length
        if end + 1 > len(stream):
            break  # incomplete frame; wait for more data
        payload = stream[off + HEADER_LEN:end]
        ok = checksum(stream[off:end]) == stream[end]
        yield off, mtype, seq, payload, ok
        off = end + 1


def describe(mtype: int, payload: bytes) -> str:
    """Human-readable payload summary."""
    if mtype == MSG_HELLO:
        n = payload[0]
        dev = payload[1:1 + n].decode("ascii")
        major, minor = payload[1 + n], payload[2 + n]
        return f"device={dev} firmware={major}.{minor}"
    if mtype == MSG_WELCOME:
        return f"session=0x{struct.unpack('>I', payload)[0]:08X}"
    if mtype == MSG_CONFIG:
        return f"interval={struct.unpack('>H', payload)[0]} s"
    if mtype == MSG_READING:
        sid, t, h, b = READING.unpack(payload)
        return f"sensor={sid} temp={t / 100:.2f} C humidity={h / 100:.2f} % battery={b} mV"
    if mtype in (MSG_ACK, MSG_NAK):
        return f"seq={struct.unpack('>H', payload)[0]}"
    return payload.hex(" ") if payload else ""
