# FSK Sensor Decode

A software-defined radio (SDR) recorded a (made-up) wireless temperature and
humidity sensor, the "BenchTemp TH-3", on 433.92 MHz. Unlike the doorbell in
[ook-signal-decode](../ook-signal-decode/), this one never switches off while
it talks: it carries its bits by switching between two frequencies (FSK).
Demodulate it, match the bytes to the notes you took while recording, and
work out how the sensor checks its own data.

| | |
| --- | --- |
| **Topic** | Wireless Analysis → Sub-GHz / ISM ([README](../../README.md#sub-ghzism)) |
| **Gear** | None; the recording is included |
| **Software** | [Universal Radio Hacker](https://github.com/jopohl/urh), [rtl_433](https://github.com/merbanan/rtl_433), or Python with NumPy |
| **Time** | 1½–2 hours |

> **Scope.** This exercise is **receive-only**. Receiving and decoding
> signals is generally legal; transmitting is regulated and isn't part of
> this exercise. With a real SDR, decode your own devices.

> **Spoilers.** [`solution/`](solution/) has the answers, a reference
> demodulator, a CRC finder, and the script that makes the recording. Leave
> it closed until you've tried.

## What you will learn

- What frequency-shift keying (FSK) looks like, and how it differs from OOK
- How an FM discriminator turns an IQ recording into a frequency trace, then bits
- What a preamble and a sync word are for, and how to find them
- How to find fields by changing one thing at a time and comparing packets
- How to read a signed temperature, and how to identify an unknown CRC

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). No radio needed.

### Software

Pick at least one. Universal Radio Hacker is the friendliest place to start;
the Python route works anywhere Python does.

| What | Version | Get it |
| --- | --- | --- |
| Universal Radio Hacker (URH) | 2.9 or newer | [URH releases](https://github.com/jopohl/urh/releases); see [LAB_SETUP](../../docs/LAB_SETUP.md#universal-radio-hacker) |
| rtl_433 | 23.11 or newer | [rtl_433 releases](https://github.com/merbanan/rtl_433/releases); see [LAB_SETUP](../../docs/LAB_SETUP.md#rtl_433) |
| inspectrum (optional) | Any | Linux and macOS; see [LAB_SETUP](../../docs/LAB_SETUP.md#inspectrum) |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/), with `numpy` and `matplotlib` from `requirements.txt` |
| CRC RevEng (optional) | 3.0 or newer | [reveng.sourceforge.io](https://reveng.sourceforge.io/) (Windows binaries included; build from source elsewhere). `solution/crc_hunt.py` does the same job for 8-bit CRCs |

### About the recording

| Property | Value |
| --- | --- |
| File | `benchtemp_433.92M_250k.cu8` |
| Sample format | 8-bit unsigned, interleaved I and Q, 127.5 = zero (what an RTL-SDR records) |
| Sample rate | 250,000 samples per second |
| Center frequency | 433.92 MHz |
| Length | About 2.2 seconds: the transmissions, with the quiet time between them cut out |

`sensor_notes.txt` is what you wrote down while recording: what the indoor
display showed after each transmission from your sensor.

### Before you start

- [ook-signal-decode](../ook-signal-decode/) introduces IQ recordings, URH,
  and rtl_433 with a simpler signal. It's worth doing first.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/fsk-sensor-decode
```

### 2. Install the Python packages (for the Python route)

```
pip install -r requirements.txt
python fsk_view.py
```

The second command writes `fsk.png`: signal strength on top and frequency
underneath, for the whole recording. You should see ten bursts in five pairs.

### 3. Look at the signal

Use one or more of these.

**Python**

```
python fsk_view.py --start 49 --length 13               # one burst
python fsk_view.py --start 50 --length 1.5 --text       # its first few bits, as text
```

**Universal Radio Hacker**

1. **File → Open**, and pick `benchtemp_433.92M_250k.cu8`. Set **Sample
   Rate** to `250000`.
2. Set the modulation to **FSK** and change the view to **Demodulated**.
   The trace now shows frequency, high and low.
3. Use **Autodetect parameters**, then look at the bits in the
   **Analysis** tab. Set **Decoding** to **Non Return To Zero (NRZ)**.

**inspectrum**

Open the file with the sample rate set to `250000`. Each burst shows up as
two parallel lines in the waterfall: one for each frequency.

Questions 1–4 go with this step.

### 4. Find the packet

Turn the frequency trace into bits (in URH, the Analysis tab does it; in
Python, threshold the frequency and sample once per bit). Find where the
repeated pattern at the start ends and the data begins. Questions 5–6 go
with this step.

### 5. Check with rtl_433

rtl_433's analyzer measures FSK bursts too:

```
rtl_433 -r benchtemp_433.92M_250k.cu8 -A
```

It reports the pulse widths and the two frequencies, but can't guess the
modulation. Write a flex decoder for it. Start with the bit width you
measured, and fill in the sync word you found in step 4:

```
rtl_433 -r benchtemp_433.92M_250k.cu8 -R 0 -X "n=benchtemp,m=FSK_PCM,s=104,l=104,r=3000,preamble={16}<sync word>"
```

On Windows, use double quotes as shown. Each burst should print one line
of `codes`, about 64 bits each.

### 6. Work out the fields

Line up the packets and compare them with `sensor_notes.txt`. Questions
7–12 go with this step.

## Questions

**The signal**

1. How is this different from the OOK doorbell? What does the signal
   strength do during a burst?
2. What are the two frequencies, relative to the center? How far apart are
   they, and where is the transmitter's own center?
3. How long is one bit? What's the bit rate?
4. How many transmissions are there, and how many bursts in each? Why
   would a sensor send everything twice?

**The packet**

5. Every burst starts with the same pattern. What is it, how long is it, and
   what's it for?
6. What comes right after it, and how do you know where the data starts?
   (Hint: it's two bytes long, and the same in every burst.)

**The fields**

7. How many bytes follow? Which ones never change?
8. Which byte or bytes are the temperature? How is −3.4 °C stored?
9. Which byte is the humidity?
10. What changed when the batteries were replaced and the channel switch
    moved? Which byte is the sensor's ID, and which bits are the channel and
    the battery warning?
11. Which transmission isn't yours? What can you tell about where it came
    from?
12. The last byte changes every time, in no obvious pattern. Find out what
    it is. (`python solution/crc_hunt.py <packet> <packet> ...` is in the
    solution folder; CRC RevEng is the full tool. Try at least once without
    them.)

**The point**

13. The display "re-pairs" with the sensor by learning its ID. What would it
    take to make the display show a temperature you chose? What stops that,
    and what doesn't? (Discuss; don't transmit.)

<details>
<summary>Hints</summary>

- 2: `rtl_433 -A` prints `Frequency offsets [F1, F2]`. In `fsk.png`, read
  the two levels off the frequency plot.
- 3: The narrowest step in the frequency trace is one bit. rtl_433 `-A`
  reports it as the most common pulse width.
- 5: 0xAA is 10101010.
- 8: Tenths of a degree, and two's complement for negative numbers.
- 10: Compare transmission 3 with transmission 4 in your notes.
- 12: A one-byte check value that depends on all the other bytes is most
  likely a CRC-8. Many radio chips compute one in hardware.

</details>

**Stretch goals**

- Write your own demodulator: `fsk_view.py`'s `inst_freq()` does the hard
  part. Find the bursts, slice the bits, find the sync word, and print the
  fields.
- Write the rtl_433 flex line so it only prints packets with a valid
  structure (look at `match=` and `bits=`).
- Look up how a real sensor family is decoded in rtl_433's source
  (`src/devices/`), and compare it with yours.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `fsk.png` frequency plot is all noise | Wrong sample rate; use `--rate 250000`, or check the file isn't truncated |
| URH shows mostly noise in Demodulated view | Modulation not set to FSK, or the noise filter is too low; use Autodetect |
| Bits look right but no sync word | The bits are inverted (high frequency = 1 here), or a bit slipped: check the bit width |
| rtl_433 prints nothing | `-R 0` with no `-X`, or the reset (`r=`) is shorter than the longest run of identical bits (about 1.8 ms) |
| rtl_433 gives one bit fewer than expected | The last bit of a burst is sometimes lost at the edge; the last byte (0xAA) isn't data |
| `crc_hunt.py` finds two answers | Both are right for packets of this length; see the solution |

## Files

| File | Purpose |
| --- | --- |
| `benchtemp_433.92M_250k.cu8` | The recording |
| `sensor_notes.txt` | What the display showed after each of your sensor's transmissions |
| `fsk_view.py` | Plots signal strength and frequency over time (or prints them) |
| `requirements.txt` | NumPy and matplotlib |
| `solution/` | Answers, a reference demodulator, a CRC finder, and the recording generator |
