# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `demod.py` | Reference demodulator: finds bursts, slices bits, finds the sync word, prints the fields and checks the CRC |
| `crc_hunt.py` | Finds an 8-bit CRC's settings from example packets by trying all of them |
| `make_recording.py` | Generates `../benchtemp_433.92M_250k.cu8` (the packet format is in its docstring) |

`python solution/demod.py` from the demo folder prints:

```
    50.0 ms  center +14.8 kHz  b57e0000d52d30  model B5 id 7E ch1 batt ok   21.3 C  45%  CRC ok
    73.7 ms  center +14.8 kHz  b57e0000d52d30  model B5 id 7E ch1 batt ok   21.3 C  45%  CRC ok
   455.9 ms  center +15.1 kHz  b57e0000d92ccb  model B5 id 7E ch1 batt ok   21.7 C  44%  CRC ok
   479.6 ms  center +15.1 kHz  b57e0000d92ccb  model B5 id 7E ch1 batt ok   21.7 C  44%  CRC ok
   877.0 ms  center +14.6 kHz  b53c010059485c  model B5 id 3C ch2 batt ok    8.9 C  72%  CRC ok
   900.7 ms  center +14.6 kHz  b53c010059485c  model B5 id 3C ch2 batt ok    8.9 C  72%  CRC ok
  1354.4 ms  center +15.2 kHz  b57e80ffde51ce  model B5 id 7E ch1 batt LOW  -3.4 C  81%  CRC ok
  1378.1 ms  center +15.2 kHz  b57e80ffde51ce  model B5 id 7E ch1 batt LOW  -3.4 C  81%  CRC ok
  1810.0 ms  center +14.3 kHz  b5a10200c63274  model B5 id A1 ch3 batt ok   19.8 C  50%  CRC ok
  1833.6 ms  center +14.3 kHz  b5a10200c63274  model B5 id A1 ch3 batt ok   19.8 C  50%  CRC ok
```

## Answers

1. The signal strength stays flat for the whole burst (about 11 ms). Only
   the frequency changes. With OOK, the strength itself is the data.
2. About **+55 kHz** and **−25 kHz** from the center (read off `fsk.png`).
   They're 80 kHz apart, so the transmitter's own center is about +15 kHz
   (slightly off frequency, like the doorbell) with a deviation of ±40 kHz.
   rtl_433 `-A` reports about +46 and −20 kHz: it averages across the
   rounded transitions, which pulls both values toward the middle.
3. About **104 µs**, so **9600 bit/s**. (26 samples per bit at 250 kHz.)
4. Five transmissions, two bursts each, 23.7 ms apart. Sending twice is a
   cheap way to survive interference: there's no acknowledgment, so the
   sensor can't know if the display heard it.
5. The preamble: **0xAA AA AA AA**, 32 alternating bits. It gives the
   receiver time to settle on the signal's level, frequency, and bit timing
   before any data arrives.
6. The sync word, **0x2DD4**. It's a fixed pattern that's unlikely to show up
   by chance, so the receiver knows exactly where the first data bit is.
   0x2DD4 is the default sync word of several common radio chips (the
   RFM69/SX1231 family, for example).
7. Seven bytes, then a final **0xAA** (a postamble, not data). Byte 0 is
   always **0xB5** (a model or packet type).
8. Bytes 3–4, a signed 16-bit big-endian number in tenths of a degree.
   21.3 °C is 0x00D5 (213); **−3.4 °C is 0xFFDE** (−34 in two's complement).
9. Byte 5: 0x2D = 45 %, 0x51 = 81 %.
10. Byte 1, the sensor ID, changed from **0x7E** to **0xA1**: many sensors
    pick a new random ID when the batteries go in, which is why the display
    had to re-pair. Byte 2 is the flags: bits 1–0 are the channel minus one
    (0x02 is channel 3), and bit 7 is the battery warning (0x80 during
    transmission 3, when the cold made the batteries sag).
11. The third, at 0.88 s: ID **0x3C**, channel 2, 8.9 °C, 72 %. It's the
    same model (0xB5, same format, valid CRC), but not in the notes, and its
    signal is about half as strong (−6 dB or so), so it's farther away. Most
    likely a neighbor's sensor, possibly outdoors.
12. A **CRC-8** over bytes 0–5: polynomial **0x07**, initial value 0x00, no
    reflection, no final XOR (catalogued as CRC-8/SMBUS). `crc_hunt.py` also
    finds poly 0x07 with init 0x95 and final XOR 0xFF. For 6-byte messages
    the two give identical results (a CRC is linear, so changing the
    initial value adds a constant that depends only on the length), so
    the packets can't tell them apart. The simpler one is the likely design.
13. Anyone who records one packet learns the ID, and the format is easy to
    rebuild with a valid CRC, so a transmitter could feed the display any
    reading. The CRC only catches accidental errors; there's no key,
    counter, or authentication. That's typical of sensors like this, and
    fine for a weather display, but not for anything that controls something.
    (Discuss; transmitting is not part of the exercise.)

## Teaching notes

- Pairing with ook-signal-decode: the doorbell shows OOK and pulse-width
  bits; this one shows FSK, NRZ bits, a preamble and sync word, multi-byte
  fields, signed values, and a CRC. Most real sensors look like one of the two.
- The neighbor's sensor is the "what's this?" moment. Students who match
  bursts to the notes by order alone get stuck at transmission 3.
- Manchester coding is common in real sensors too. A variant: change
  `packet_bits()` to Manchester-encode the payload and ask students to spot it
  (each bit becomes 01 or 10, so the bit rate looks doubled and long runs
  disappear).

## What was tested

| Check | Result |
| --- | --- |
| `make_recording.py` regenerates the file | Works |
| `fsk_view.py` plot (whole file and one burst) and `--text` | Works; plots checked by eye |
| `demod.py` | All 10 bursts decoded, CRCs valid |
| rtl_433 23.11 `-A` and the flex decoder in step 5 (single and double quotes) | `-A` detects FSK and reports the timings; the flex decoder prints all 10 packets (63–64 bits each) |
| `crc_hunt.py` on the five packets | Two equivalent matches, as above, in about 2 seconds |
| URH, inspectrum | Not run |
| Windows, macOS | Not run; the Python scripts have no OS-specific code |
