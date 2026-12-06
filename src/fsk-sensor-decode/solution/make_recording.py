"""
Generate the IQ recording for this demo: a made-up 433.92 MHz wireless
temperature and humidity sensor, the "BenchTemp TH-3", recorded the way an
RTL-SDR would record it.

The sensor uses 2-FSK (two tones, no on/off keying), NRZ, 9600 bit/s, the
packet format of many cheap FSK radio chips:

    preamble   0xAA AA AA AA   (alternating bits, for the receiver to lock on)
    sync word  0x2D D4
    payload    7 bytes, most significant bit first:
        0  model       0xB5
        1  sensor ID   picked at random when the batteries go in
        2  flags       bit 7: battery low; bits 1-0: channel - 1
        3-4 temperature, signed 16-bit big-endian, tenths of a degree C
        5  humidity    percent
        6  CRC-8       poly 0x07, init 0x00, over bytes 0-5 (CRC-8/SMBUS)
    postamble  0xAA            (so the receiver doesn't lose the last bits)

A 1 is the higher tone. Each reading is sent twice, 12 ms apart.

The recording holds five readings with the quiet time between them cut out
(about 0.4 s of silence each): the student's sensor four times, and a
neighbor's sensor once. The student's notes (../sensor_notes.txt) list what
the display showed for the student's four.

    python make_recording.py
    python make_recording.py --seed 7
"""

import argparse
import os

import numpy as np

RATE = 250_000
BITRATE = 9600
CARRIER = 15_000          # relative to the recording's center
DEVIATION = 40_000        # +/- Hz
REPEAT_GAP = 0.012

# (sensor ID, battery low, channel, temperature C, humidity %)
READINGS = [
    (0x7E, False, 1, 21.3, 45),
    (0x7E, False, 1, 21.7, 44),
    (0x3C, False, 2, 8.9, 72),      # the neighbor's
    (0x7E, True, 1, -3.4, 81),
    (0xA1, False, 3, 19.8, 50),     # new batteries, switch on 3
]


def crc8(data, poly=0x07, init=0x00):
    c = init
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def payload(sensor_id, batt_low, channel, temp_c, humidity):
    t = round(temp_c * 10) & 0xFFFF
    body = bytes([0xB5, sensor_id, (0x80 if batt_low else 0) | (channel - 1),
                  t >> 8, t & 0xFF, humidity])
    return body + bytes([crc8(body)])


def packet_bits(data):
    raw = bytes([0xAA] * 4 + [0x2D, 0xD4]) + data + bytes([0xAA])
    return [(b >> (7 - i)) & 1 for b in raw for i in range(8)]


def freq_track(bits):
    spb = RATE / BITRATE
    n = round(len(bits) * spb)
    idx = np.minimum((np.arange(n) / spb).astype(int), len(bits) - 1)
    f = np.where(np.array(bits)[idx] == 1, DEVIATION, -DEVIATION).astype(np.float64)
    # Gaussian-ish smoothing of the frequency changes, like a GFSK radio chip.
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4.5) ** 2)
    return np.convolve(f, k / k.sum(), mode="same")


def build(seed):
    rng = np.random.default_rng(seed)
    freq, amp = [np.zeros(round(0.05 * RATE))], [np.zeros(round(0.05 * RATE))]
    for r in READINGS:
        f = freq_track(packet_bits(payload(*r)))
        gap = np.zeros(round(REPEAT_GAP * RATE))
        level = 0.45 if r[0] != 0x3C else 0.2        # the neighbor is farther away
        ramp = np.minimum(1, np.minimum(np.arange(len(f)), np.arange(len(f))[::-1]) / 40)
        for _ in range(2):
            freq += [f, gap]
            amp += [level * ramp, gap]
        tail = np.zeros(round(rng.uniform(0.35, 0.45) * RATE))
        freq.append(tail)
        amp.append(tail)
    f = np.concatenate(freq) + CARRIER
    a = np.concatenate(amp)
    n = len(f)
    t = np.arange(n) / RATE
    f = f + 300 * np.sin(2 * np.pi * 0.4 * t)                 # slow crystal drift
    phase = 2 * np.pi * np.cumsum(f) / RATE + rng.uniform(0, 2 * np.pi)
    iq = a * np.exp(1j * phase) + rng.normal(0, 0.04, n) + 1j * rng.normal(0, 0.04, n)
    out = np.empty(2 * n, dtype=np.uint8)
    out[0::2] = np.clip(np.round(127.5 + 127.5 * iq.real), 0, 255)
    out[1::2] = np.clip(np.round(127.5 + 127.5 * iq.imag), 0, 255)
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Generate the BenchTemp FSK recording.")
    ap.add_argument("--seed", type=int, default=3, help="Noise seed. Default: 3.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "benchtemp_433.92M_250k.cu8"))
    a = ap.parse_args()
    data = build(a.seed)
    data.tofile(a.output)
    print(f"Wrote {os.path.normpath(a.output)}: {len(data)} bytes, {len(data) / 2 / RATE:.2f} s")
    for r in READINGS:
        print(f"  id 0x{r[0]:02X} ch{r[2]} {r[3]:5.1f} C {r[4]:3d}%  batt {'LOW' if r[1] else 'ok '}  "
              f"payload {payload(*r).hex()}")


if __name__ == "__main__":
    main()
