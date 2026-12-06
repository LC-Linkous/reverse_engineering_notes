# Power Side-Channel: PIN Recovery

The (made-up) BenchLock keypad checks a 4-digit PIN on a small
microcontroller. A current probe on the chip's power pin records what it does
while it checks a guess. `device.py` plays the part of that chip: give it a
guess, and it tells you "accepted" or "rejected" and hands back the power
trace. Recover the PIN from the traces in far fewer than 10,000 tries.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Side-channel Analysis ([README](../../README.md#side-channel-analysis)) |
| **Gear** | None; `device.py` simulates the chip and the probe |
| **Software** | Python 3 with NumPy (matplotlib for plots) |
| **Time** | About an hour |

> **Scope.** The keypad and its traces are simulated. On real hardware, a
> power measurement means a shunt resistor or current probe on a device you
> own, and an oscilloscope or a capture board such as a ChipWhisperer.

> **Spoilers.** [`solution/`](solution/) has the answers and a script that
> does the whole attack. Leave it closed until you've tried.

> **No peeking in `device.py`.** The PIN is in there, the same way it's in a
> real chip. Reading it out of the code is the software version of decapping
> the chip. Use the traces.

## What you will learn

- What a power trace looks like, and how to tell a device's steps apart in one
- Why an early-exit comparison leaks how many digits are right
- Why traces need lining up (alignment) before they can be compared or averaged
- How averaging reduces noise, and how many captures that takes
- What a constant-time comparison is, and why it stops this attack

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/); see [LAB_SETUP](../../docs/LAB_SETUP.md#python) |
| NumPy, matplotlib | Any recent | Installed in step 2 from `requirements.txt` |

### Before you start

- Nothing. If you've never looked at an oscilloscope trace, the
  [Power Analysis](../../README.md#power-analysis) section of the main README
  is a short introduction.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/power-side-channel
```

### 2. Install dependencies

```
pip install -r requirements.txt
```

On Windows, use `python` (or `py`); on macOS and Linux, `python3` may be the
name. A virtual environment is a good idea; see
[LAB_SETUP](../../docs/LAB_SETUP.md#python).

### 3. Try a PIN

```
python device.py 0000 --plot trace.png
```

Expected output: `PIN 0000: rejected; saved trace.npy (2000,)` and a plot,
`trace.png`, showing 2 ms of the chip's power use. The trace is one sample per
microsecond.

Try a few different guesses and plot each one. Questions 1–3 go with this step.

### 4. Compare guesses

`compare.py` captures several guesses, lines them up, and plots them on top
of each other:

```
python compare.py 0000 1000 2000 3000 4000 5000 6000 7000 8000 9000
```

Expected output: `Wrote compare.png`. Nine of the ten traces should look the
same. If you don't have matplotlib, add `--text` for a summary instead.

Questions 4–6 go with this step.

### 5. Recover the PIN

Work out the rest of the PIN, one digit at a time. You can do it by hand with
`compare.py`, or write a short script using `capture()` from `device.py`:

```python
from device import capture
accepted, trace = capture("1234")
```

Check your answer with `python device.py <PIN>`. It should print `ACCEPTED`.

Questions 7–9 go with this step.

### 6. Make it harder

A real probe is noisier. Repeat step 4 with `--noise 0.5`, then `--noise 1.0`
(the default is 0.12), and add `--repeat` to average several captures per
guess: try 4, 16, and 64. Question 10 goes with this step.

```
python compare.py 0000 4000 --noise 0.5 --repeat 16
```

## Questions

1. The trace has distinct bumps. The first big one comes when the chip
   receives the guess over its serial line. What comes after it? Count the
   repeated, similar-looking blocks.
2. Line up two traces of the *same* guess. Do they start at the same time?
   Why would a real capture also wander a little?
3. How long does one check take, from the first bump to the end of the
   activity?
4. Which first digit makes its trace different from the other nine? How is
   it different?
5. What does that tell you about how the chip compares a guess with the PIN?
   Write the comparison as a few lines of pseudocode.
6. `compare.py` lines traces up on the first bump. What would go wrong without
   that step, especially when averaging?
7. What's the PIN?
8. How many guesses (not captures) did it take, at most? How does that
   compare to trying all 10,000?
9. Look at what the trace does when the right PIN is entered. What is the
   chip doing then?
10. With more noise, how many captures per guess did you need to average to
    see the difference? Roughly how does the noise fall as you average more
    captures?
11. Rewrite your pseudocode from question 5 so the trace looks the same no
    matter how many digits are right. What else would a real device add to
    slow this attack down?
12. The "rejected" answer alone leaks nothing here. Which part of the trace
    could you have timed with a stopwatch, a microphone, or a phone camera
    instead of a current probe?

## What to look for

- Every correct digit makes the check take one block longer. That is the
  whole leak: the chip stops at the first wrong digit.
- The size of a single compare bump also changes slightly with the digit you
  send (look closely at an averaged trace). That's the start of the much
  stronger attacks used on encryption keys, called correlation power analysis.
- Real traces are noisier, longer, and less regular than these. The steps are
  the same: find the operation, line the traces up, average, and compare.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `ModuleNotFoundError: numpy` | Run step 2, in the same Python you run the scripts with |
| `ValueError: a guess is exactly four digits` | Guesses are four digits with leading zeros, like `0420` |
| `compare.py` traces don't line up | The first bump didn't cross the threshold; with lots of noise, use `--repeat` or lower `threshold` in `align()` |
| `ImportError: from device import capture` | Run your script from this folder, or copy `device.py` next to it |
| No `compare.png`, a matplotlib error | Use `--text`, or `pip install matplotlib` |

## Files

| File | Purpose |
| --- | --- |
| `device.py` | The simulated keypad chip and current probe; tries a PIN and saves its trace |
| `compare.py` | Captures several guesses, aligns them, and overlays them |
| `requirements.txt` | NumPy and matplotlib |
| `solution/` | Answers and a complete attack script |
