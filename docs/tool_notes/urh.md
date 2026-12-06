# Universal Radio Hacker (URH)

A graphical tool for investigating wireless protocols: it loads or records
IQ data, demodulates it, and helps you turn the bits into labeled fields.

| | |
| --- | --- |
| **Category** | [Wireless Tools](../../README.md#wireless-tools) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS, Linux |
| **Official docs** | [github.com/jopohl/urh](https://github.com/jopohl/urh) (the README links a user guide) |

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#universal-radio-hacker).

## First steps

1. **File → Open** an IQ file. URH reads `.complex` (32-bit float),
   `.complex16u` / `.cu8` (8-bit unsigned, RTL-SDR), `.complex16s` / `.cs8`
   (8-bit signed, HackRF), and `.wav`.
2. Set the signal's **sample rate**; it can't tell from the file.
3. Switch the view from **Analog** to **Demodulated**, and set the
   **modulation** (ASK covers on-off keying; FSK; PSK).
4. **Autodetect parameters**, then check the bit length it picked against
   the shortest pulse you can measure.
5. In the **Analysis** tab, line up repeated messages, label fields (IDs,
   counters, checksums), and compare messages.

## Common problems

| Symptom | Fix |
| --- | --- |
| Noise, or a flat line | Sample rate not set, or the view is still **Analog** |
| Too many bits, in repeating groups | The bit length is one pulse width, not the full bit period; set it to the period you measured |
| Bits are inverted compared with another tool | Polarity is a convention; URH has a decoding option to invert |

## Used in

- [ook-signal-decode](../../src/ook-signal-decode/)
- [fsk-sensor-decode](../../src/fsk-sensor-decode/)
