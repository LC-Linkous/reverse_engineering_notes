# UART Baud Hunt

The (made-up) BenchCam BC-200's board has an unlabeled 4-pin header. A logic
analyzer was clipped to two of its pins while the camera booted, and someone
typed at it. Nobody wrote down the serial settings. Work out the baud rate
from the signal, decode the console, and find out what the boot log and the
bootloader give away.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis ([README](../../README.md#signal-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [PulseView](https://sigrok.org/wiki/Downloads) (sigrok), or Python 3 |
| **Time** | About an hour |

> **Scope.** The capture is generated for this exercise. On real hardware,
> only connect to devices you own; a debug console often gives full control
> of the device.

> **Spoilers.** [`solution/`](solution/) has the answers, a Python decoder,
> and the script that makes the capture. Leave it closed until you've tried.

## What you will learn

- What a UART frame looks like: idle high, a start bit, 8 data bits (least
  significant first), a stop bit
- How to find an unknown baud rate by measuring bits, and why to measure several
- How to tell a device's transmit line from its receive line
- What a bootloader console reveals, and why "Hit any key to stop autoboot" matters

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| PulseView | 0.4.2 or a nightly build | [sigrok.org/wiki/Downloads](https://sigrok.org/wiki/Downloads); see [LAB_SETUP](../../docs/LAB_SETUP.md#pulseview) |
| Python (optional) | 3.8 or newer | For the reference decoder in `solution/`; no packages needed |

### Before you start

- [i2c-logic-capture](../i2c-logic-capture/) covers opening a capture and
  adding a decoder in PulseView. The
  [PulseView tool note](../../docs/tool_notes/pulseview-sigrok.md) is a quick reminder.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/uart-baud-hunt
```

### 2. Open the capture

Open `boot-uart.sr` in PulseView (**File → Open**). You should see two
channels, **D0** and **D1**, about 9 seconds long. If the `.sr` file won't
open, use **File → Import** with `boot-uart.vcd`.

### 3. Measure a bit

1. Zoom in on a burst of activity on the busier channel until you can see
   individual pulses.
2. Find the narrowest pulses. Use the cursors (click and drag in the time
   ruler at the top) to measure one, then measure a pulse that's several bits
   wide and divide by the number of bits.
3. Work out the baud rate: 1 / (bit time). Round to the nearest standard
   rate (9600, 19200, 38400, 57600, 115200, ...).

Questions 1–3 go with this step.

### 4. Decode

1. **Add protocol decoder** → **UART**.
2. In its settings, set **RX** to the busier channel (it's the camera's
   transmit line, which your adapter would receive), set the baud rate, and
   leave 8 data bits, no parity, 1 stop bit.
3. Set **TX** to the other channel to decode it as well.
4. To read the whole log at once, right-click the decoder's row and export
   its annotations, or use sigrok-cli:

   ```
   sigrok-cli -i boot-uart.sr -P uart:rx=D0:baudrate=<rate> -B uart=rx
   ```

Questions 4–9 go with this step.

## What to look for

**The signal (step 3)**

1. Which channel is the camera talking on, and which carries what someone
   typed? How can you tell without decoding?
2. What's the bit time, and the baud rate? Why is measuring a pulse that's
   several bits wide more accurate than measuring one bit, especially at this
   sample rate?
3. Set the decoder to a wrong rate (try 9600 or 57600). What does the output
   look like, and what errors does the decoder report?

**The boot log (step 4)**

4. What bootloader and version does the camera use, and what processor and RAM?
5. What flash chip does the bootloader detect, and how big is it?
6. What was typed, and when? What did that do to the boot?
7. What does `printenv` show? Write down the partition layout from
   `bootargs`. If you did [firmware-carving](../firmware-carving/), compare it
   with that image's header.
8. What does `bootcmd` read from flash, and where to? (The next demo,
   [spi-flash-dump](../spi-flash-dump/), watches it happen.)
9. Read the end of the log. What services start, and which one shouldn't
   be there? What does the camera wait for at the very end?

**The point**

10. Someone has this console and the U-Boot prompt. What could they change
    with `setenv` before typing `boot`? What should a production device do
    differently?

<details>
<summary>Hints</summary>

- 1: A UART line idles high. One line has a lot of traffic; the other only
  a few short bursts.
- 2: At 1 MHz sampling, a sample is 1 µs. A bit near 8.7 µs comes out as 8 or 9 samples.
- 3: Look for framing errors: the decoder expects the stop bit to be high.
- 6: U-Boot stops counting down when it receives any character.
- 7: `mtdparts=spi0.0:4k(header),4k(dtb),...` lists sizes in order from offset 0.
- 10: Look up U-Boot's `init=` kernel argument, and `bootdelay`.

</details>

**Stretch goals**

- Write your own decoder: find each falling edge (a start bit), sample in the
  middle of each following bit, and assemble the bytes. `solution/decode_uart.py`
  is one way.
- Make a variant at another rate (`python solution/make_capture.py --baud 57600 -o test`)
  and find its rate without looking.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Decoder shows only framing errors | Wrong baud rate, or the channels are swapped |
| Decoded text is readable but with odd characters at the countdown | Normal: U-Boot sends backspaces to redraw the number |
| PulseView is slow on the whole capture | Zoom into one burst; decoding the full 9 s takes a moment |

## Files

| File | Purpose |
| --- | --- |
| `boot-uart.sr` | The capture (2 channels, 1 MHz) |
| `boot-uart.vcd` | The same capture as a Value Change Dump, for import |
| `solution/` | Spoilers: answers, a Python decoder, and the capture generator |
