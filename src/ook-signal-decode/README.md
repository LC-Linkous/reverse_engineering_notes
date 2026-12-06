# OOK Signal Decode

A software-defined radio (SDR) recorded a (made-up) wireless doorbell remote,
the "BenchBell", being pressed twice on 433.92 MHz. Turn the raw radio
samples into bits, work out what the bits mean, and decide whether this
remote could be copied.

| | |
| --- | --- |
| **Topic** | Wireless Analysis → Sub-GHz / ISM ([README](../../README.md#wireless-analysis)) |
| **Gear** | None; the recording is included |
| **Software** | [Universal Radio Hacker](https://github.com/jopohl/urh), [rtl_433](https://github.com/merbanan/rtl_433), or Python with NumPy |
| **Time** | 1–2 hours |

> **Scope.** This exercise is **receive-only**. Receiving and decoding
> signals is generally legal; **transmitting**, including replaying a
> recorded remote, is regulated (in the US, by the FCC), can open things that
> aren't yours, and is not part of this exercise. If you capture your own
> devices with a real SDR, keep to devices you own.

> **Spoilers.** [`solution/`](solution/) has the answers, a reference
> demodulator, and the script that makes the recording. Leave it closed until you've tried.

## What you will learn

- What an IQ recording is, and how to load one
- What on-off keying (OOK) looks like, and how pulse-width encoding carries bits
- How to measure pulses and gaps, and turn them into bits
- How to tell a fixed-code remote from a rolling-code one, and why it matters
- How decoders like rtl_433 recognize signals, and where their assumptions can mislead you

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). No radio needed.

### Software

Pick at least one. Universal Radio Hacker is the friendliest place to start;
the Python route works anywhere Python does.

| What | Version | Get it |
| --- | --- | --- |
| Universal Radio Hacker (URH) | 2.9 or newer | [URH releases](https://github.com/jopohl/urh/releases): Windows `.exe` installer, macOS `.dmg`. Linux: `pip install urh` (see the URH README) |
| rtl_433 | 23.11 or newer | [rtl_433 releases](https://github.com/merbanan/rtl_433/releases): Windows `.zip`, macOS (Apple Silicon) `.zip`, Linux builds; or `sudo apt install rtl-433` / `brew install rtl_433` |
| inspectrum (optional) | Any | Linux: `sudo apt install inspectrum`; macOS: `brew install inspectrum` |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/), with `numpy` and `matplotlib` from `requirements.txt` |

### About the recording

`benchbell_433.92M_250k.cu8` is the format an RTL-SDR records:

| Property | Value |
| --- | --- |
| Sample format | 8-bit unsigned, interleaved I and Q (`I0 Q0 I1 Q1 ...`), 127.5 = zero |
| Sample rate | 250,000 samples per second (250 kHz) |
| Center frequency | 433.92 MHz |
| Length | About 1.2 seconds |

The file name carries the frequency and sample rate, a convention rtl_433
reads automatically. Other tools ask you for the sample rate when you open
the file.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/ook-signal-decode
```

### 2. Install the Python packages (for the Python route)

```
pip install -r requirements.txt
python iq_envelope.py
```

The second command prints the recording's length and signal levels and
writes `envelope.png`. Open it: you should see two groups of bursts, about
half a second apart.

### 3. Look at the recording

Use one or more of these.

**Universal Radio Hacker**

1. **File → Open**, and pick `benchbell_433.92M_250k.cu8`.
2. In the signal's details, set **Sample Rate** to `250000` (250k).
3. Change the view from **Analog** to **Demodulated**, with modulation set
   to **ASK** (URH's name for amplitude keying, which includes OOK).
4. Use **Autodetect parameters**, then check the bits in the
   **Analysis** tab.

**inspectrum**

1. Open the file and set the sample rate to `250000`.
2. The waterfall shows the bursts as a short line slightly above center.
   Right-click a burst → **Add derived plot → Add amplitude plot**.

**Python**

```
python iq_envelope.py --start 120 --length 60              # one frame, as an image
python iq_envelope.py --start 131 --length 4 --text        # the first few pulses, as text
```

Questions 1–5 go with this step.

### 4. Decode the bits

Measure the pulses (URH and inspectrum both have cursors for this; in
Python, threshold the envelope and count samples). Turn each pulse into a
bit, and group the bits into frames. Questions 6–8 go with this step.

### 5. Check with rtl_433

rtl_433 is a decoder for hundreds of sensors and remotes on these bands. Run
its pulse analyzer on the recording:

```
rtl_433 -r benchbell_433.92M_250k.cu8 -A
```

It measures the pulses for you and suggests a "flex" decoder line at the
end. Then try running its built-in decoders:

```
rtl_433 -r benchbell_433.92M_250k.cu8
```

Questions 9–10 go with this step.

## What to look for

**The signal (step 3)**

1. How many times was the remote pressed? How many bursts are in each press?
2. Where is the signal relative to the center frequency? (In inspectrum,
   it's the line's position; rtl_433 `-A` reports a frequency offset.) Why might
   a remote be slightly off frequency?
3. What kind of modulation is it? What changes when the transmitter sends a
   1 compared with a 0?
4. Measure the pulses. How many different pulse widths are there, and how
   long is each? What about the gaps?
5. Each burst starts with something different from the rest. What is it, and
   what's it for?

**The bits (step 4)**

6. How many bits are in a frame? Write out one frame from each press.
7. Which bits are the same in both presses, and which change? What might
   each part be?
8. Are the six repeats in a press identical? Is anything in the frame a
   counter, a timestamp, or anything else that changes? What does that make
   this remote: fixed code or rolling code?

**The tools (step 5)**

9. rtl_433's suggested flex decoder gives a different hex value from yours.
   Why, and which option fixes it? (Try `rtl_433 -r FILE -R 0 -X '<the suggested line>,invert'`.)
10. rtl_433's built-in decoders name a real product. Does that mean this is
    that product? What does it tell you?

**The point**

11. Someone with a $30 SDR records this remote once. What can they do with
    that recording, and what would a better design use instead? (Discuss;
    don't transmit.)

<details>
<summary>Hints</summary>

- 2: Look at where the bursts sit in the waterfall, or at the
  `Frequency offsets` line of `rtl_433 -A`.
- 4: There are two pulse widths, about 3:1. The bit period is the same for
  every bit.
- 5: The first pulse in each burst is followed by a much longer gap than any other.
- 6: A short pulse is a 0 and a long pulse is a 1 here, but that's a
  convention, not a rule.
- 7: Many remotes use a 20-bit ID plus 4 bits for the buttons.
- 9: Compare your bits with rtl_433's bit by bit.

</details>

**Stretch goals**

- Write your own demodulator in Python: threshold the envelope, measure pulse
  widths, and print the frames. `iq_envelope.py` loads the file for you.
- Write an rtl_433 flex decoder line that prints exactly 24 bits per frame,
  with your values.
- Look up "EV1527" and "rolling code (KeeLoq)" and compare the two designs.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| URH shows noise or a flat line | Sample rate not set to 250000, or the view is still **Analog** |
| URH's bits look inverted or too many | Its autodetect picked a different pulse length; set the bit length to the bit period you measured |
| rtl_433 prints nothing with `-r` | Check the file name; rtl_433 reads the sample rate from the `_250k` part |
| `iq_envelope.py` can't write an image | `pip install matplotlib`, or use `--text` |

## Files

| File | Purpose |
| --- | --- |
| `benchbell_433.92M_250k.cu8` | The recording: 8-bit IQ, 250 kHz, centered on 433.92 MHz |
| `iq_envelope.py` | Shows the signal's strength over time, as an image or text |
| `requirements.txt` | Python packages (`numpy`, `matplotlib`) |
| `solution/` | Spoilers: answers, a reference demodulator, and the recording generator |
