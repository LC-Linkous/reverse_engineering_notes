"""
Generate the IQ recording for this demo: a made-up 433.92 MHz wireless
doorbell remote (the "BenchBell") pressed twice, recorded the way an
RTL-SDR would record it.

The remote uses on-off keying (OOK) with pulse-width encoding, like many
cheap fixed-code remotes:
    sync   one short pulse, then a long gap (31 short periods)
    0      short pulse (350 us), long gap (1050 us)
    1      long pulse (1050 us), short gap (350 us)
    frame  sync + 24 bits: a 20-bit remote ID, then a 4-bit button code
Each press sends the same frame 6 times.

The file is 8-bit unsigned interleaved I/Q (.cu8) at 250 kHz, centered on
433.92 MHz, with the remote 40 kHz above center (as if slightly off
frequency), plus noise. The name follows rtl_433's convention, so
rtl_433 picks up the center frequency and sample rate from it.

    python make_recording.py
    python make_recording.py --remote-id 0x1F00D --seed 3
"""

import argparse
import os

import numpy as np

RATE = 250_000
CENTER = 433.92e6
OFFSET = 40_000          # remote's carrier, relative to the recording's center
SHORT, LONG = 350e-6, 1050e-6
REPEATS = 6

BUTTONS = [("ring", 0b0001), ("chime select", 0b0100)]


def frame_bits(remote_id, button):
    value = (remote_id << 4) | button
    return [(value >> i) & 1 for i in range(23, -1, -1)]


def envelope(remote_id, button):
    """On/off envelope for one press: REPEATS frames."""
    def run(level, seconds):
        return np.full(round(seconds * RATE), level, dtype=np.float32)

    frame = [run(1, SHORT), run(0, 31 * SHORT)]  # sync
    for b in frame_bits(remote_id, button):
        frame += [run(1, LONG), run(0, SHORT)] if b else [run(1, SHORT), run(0, LONG)]
    one = np.concatenate(frame)
    return np.concatenate([one] * REPEATS + [run(0, 31 * SHORT)])


def build(remote_id, seed):
    rng = np.random.default_rng(seed)
    silence = lambda s: np.zeros(round(s * RATE), dtype=np.float32)
    env = np.concatenate([
        silence(0.12), envelope(remote_id, BUTTONS[0][1]),
        silence(0.35), envelope(remote_id, BUTTONS[1][1]),
        silence(0.15),
    ])
    # Soften the edges a little, the way a real transmitter's filter would.
    k = np.ones(6, dtype=np.float32) / 6
    env = np.convolve(env, k, mode="same")

    n = len(env)
    t = np.arange(n) / RATE
    drift = 120 * np.sin(2 * np.pi * 0.7 * t)  # a little frequency wander, Hz
    phase = 2 * np.pi * np.cumsum(OFFSET + drift) / RATE + rng.uniform(0, 2 * np.pi)
    signal = 0.55 * env * np.exp(1j * phase)
    noise = (rng.normal(0, 0.045, n) + 1j * rng.normal(0, 0.045, n))
    iq = signal + noise

    out = np.empty(2 * n, dtype=np.uint8)
    out[0::2] = np.clip(np.round(127.5 + 127.5 * iq.real), 0, 255)
    out[1::2] = np.clip(np.round(127.5 + 127.5 * iq.imag), 0, 255)
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Generate the BenchBell IQ recording.")
    ap.add_argument("--remote-id", type=lambda s: int(s, 0), default=0x5A3C9,
                    help="20-bit remote ID. Default: 0x5A3C9.")
    ap.add_argument("--seed", type=int, default=433, help="Noise seed. Default: 433.")
    ap.add_argument("-o", "--output", default=os.path.join(here, "..", "benchbell_433.92M_250k.cu8"))
    a = ap.parse_args()
    if not 0 <= a.remote_id < 1 << 20:
        ap.error("--remote-id must fit in 20 bits")
    data = build(a.remote_id, a.seed)
    data.tofile(a.output)
    secs = len(data) / 2 / RATE
    print(f"Wrote {os.path.normpath(a.output)}: {len(data)} bytes, {secs:.2f} s at {RATE // 1000} kHz")
    for name, code in BUTTONS:
        v = (a.remote_id << 4) | code
        print(f"  {name:<13} frame 0x{v:06X} = {v:024b}")


if __name__ == "__main__":
    main()
