# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `demod.py` | Reference demodulator using only NumPy: envelope, threshold, pulse widths, frames |
| `make_recording.py` | Generates `../benchbell_433.92M_250k.cu8` |

## The signal

| Property | Value |
| --- | --- |
| Modulation | OOK (on-off keying): carrier on or off |
| Carrier | About +40 kHz from center (433.96 MHz), wandering by ±120 Hz |
| Sync | 350 µs pulse, then a 10.85 ms gap (31 × 350 µs) |
| Bit 0 | 350 µs pulse, 1050 µs gap |
| Bit 1 | 1050 µs pulse, 350 µs gap |
| Bit period | 1400 µs |
| Frame | Sync + 24 bits: 20-bit remote ID, 4-bit button code |
| Repeats | 6 per press |

This is the same layout as the common EV1527 encoder chip used in many
cheap remotes and doorbells.

## Answers

1. Two presses, about half a second apart, each with six bursts (frames).
2. About **+40 kHz** above center (`rtl_433 -A` reports +38.6 kHz for the
   strongest frame). Cheap remotes use loosely tuned oscillators, and
   recording slightly off center also keeps the signal away from the SDR's
   own DC spike at 0 Hz.
3. **OOK**: the carrier is either on or off. The information is in how long
   each "on" lasts.
4. Two pulse widths, **350 µs** and **1050 µs** (3:1), with gaps of 1050 µs
   and 350 µs, so every bit takes **1400 µs**. One much longer gap, about
   10.8 ms, comes after the first pulse of each burst.
5. A **sync**: one short pulse and a long gap, so the receiver knows a frame
   is starting.
6. **24 bits.** Press 1: `0101 1010 0011 1100 1001 0001` = `0x5A3C91`.
   Press 2: `0101 1010 0011 1100 1001 0100` = `0x5A3C94`.
7. The first 20 bits (`0x5A3C9`) are the same: the remote's **ID**. The last
   4 change: the **button** (`0001` for ring, `0100` for chime select).
8. All six repeats are identical, and nothing changes between presses except
   the button bits. It's a **fixed-code** remote: the same button always
   sends the same 24 bits.
9. rtl_433's `OOK_PWM` treats a **short pulse as 1**; this remote (and the
   answers above) use short = 0, so rtl_433's bits are the inverse
   (`0xA5C36E` instead of `0x5A3C91`). Adding `invert` to the flex decoder
   line fixes it. Without a `bits=24` limit, rtl_433 also counts the next
   frame's sync pulse as a 25th bit.
   A clean line: `-R 0 -X 'n=benchbell,m=OOK_PWM,s=350,l=1050,r=12000,g=2000,bits=24,invert'`.
10. rtl_433's built-in decoders report it as an **Akhan-100F14** with ID
    `0x5a3c9` and button `0x1` / `0x4`. That decoder matches the EV1527-style
    layout, which many unrelated products share. It identifies the **format**,
    not the product: a decoder's label is a lead, not proof.
11. A fixed code can be recorded once and **replayed** to ring the bell
    (or open a gate, for remotes that do). Doing that is illegal in many
    places and isn't part of this exercise. Better designs use a **rolling code**
    (a counter encrypted with a key the receiver shares, such as KeeLoq), or
    a challenge-response protocol, so a recorded frame doesn't work twice.

## Tool notes

- **URH**: opens `.cu8` directly (it lists `*.cu8` as "Complex16 unsigned").
  Set the sample rate to 250000. If its ASK autodetect picks the 350 µs pulse
  as the bit length, each 1400 µs bit comes out as four symbols (`1000` for
  0, `1110` for 1), and students have to map those back to bits. That's a
  good discussion of what a "bit" is at each layer. Check what it picks
  before class; this wasn't run here.
- **rtl_433**: tested with 23.11. `-A` prints a pulse analysis and a
  suggested flex decoder; the built-in decoders report the Akhan-100F14
  frames for 5 of the 6 repeats in each press.
- **Python**: `python demod.py` prints the pulse-width histogram and all
  12 frames.

## Rebuilding and variants

```
python make_recording.py
python make_recording.py --remote-id 0x1F00D --seed 3
```

`--remote-id` changes the 20-bit ID; the buttons, timing, and repeats stay
the same. Change `BUTTONS`, `SHORT`/`LONG`, or `OFFSET` in the script for
bigger variations.

## What was tested

The recording was decoded with rtl_433 23.11 (`-A`, the built-in decoders,
and the flex decoder above, with and without `invert`) and with `demod.py`,
all giving the same bits. URH and inspectrum haven't been run on it here;
URH's source lists `.cu8` as a supported format.
