# I2C Logic Capture

A logic analyzer was clipped onto the I2C bus of a (made-up) board while it
booted. The capture holds about 13 ms of traffic between the board's
microcontroller, an EEPROM, and a temperature sensor. Decode the bus, then
use the parts' datasheets to work out what every byte means.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis / Component ID ([README](../../README.md#hardware-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [PulseView](https://sigrok.org/wiki/Downloads) (sigrok) |
| **Time** | About an hour |

> **Scope.** The capture is generated for this exercise. On real hardware,
> clip onto buses of boards you own; a logic analyzer only listens, but what
> you learn from someone else's device may still be covered by its license
> or by law.

> **Spoilers.** [`solution/`](solution/) has the answers, a decoder in plain
> Python, and the script that makes the capture. Leave it closed until you've tried.

## What you will learn

- How to read I2C on a logic analyzer: START, STOP, addresses, ACK and NAK
- How to work out which wire is the clock when the channels aren't labeled
- How to identify parts on a bus from their addresses and datasheets
- How an EEPROM's random read, page write, and write-cycle polling look on the wire
- Why anything an external chip stores is readable by anyone with a probe

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| PulseView | 0.4.2 or a nightly build (nightlies recommended) | [sigrok.org/wiki/Downloads](https://sigrok.org/wiki/Downloads): Windows installer, Linux AppImage, or macOS DMG. The macOS build is for Intel Macs; on Apple Silicon it runs under Rosetta. |
| Python 3 (optional) | 3.8 or newer | Only for the reference decoder in `solution/` |

### Datasheets

Keep these open; most of the answers are in them.

| Part | Address on this bus | Datasheet |
| --- | --- | --- |
| Microchip 24LC02B, 2 Kbit (256 × 8) I2C EEPROM | ? | [Product page](https://www.microchip.com/en-us/product/24LC02B) (datasheet DS20001709) |
| NXP LM75B, I2C temperature sensor | ? | [LM75B datasheet](https://www.nxp.com/docs/en/data-sheet/LM75B.pdf) |

### Before you start

- Know what a clock and a data line are, and that I2C uses one of each.
  The main README's [Hardware Analysis](../../README.md#hardware-analysis)
  section covers the basics.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/i2c-logic-capture
```

### 2. Install PulseView and open the capture

1. Install PulseView from the downloads page (on Linux, make the AppImage
   executable with `chmod +x` and run it).
2. **File → Open**, and pick `boot-i2c.sr`. You should see two channels,
   **D0** and **D1**, with about 13 ms of activity.
3. If `.sr` files won't open, use **File → Import** and choose the Value
   Change Dump (VCD) format, then pick `boot-i2c.vcd`; it holds the same signals.

Zoom with the mouse wheel and drag to scroll. Click a channel name to change
its color or rename it.

### 3. Work out which channel is the clock

Zoom in on a burst of activity. Questions 1–2 go with this step. When you
know, rename the channels **SCL** and **SDA**.

### 4. Add the I2C decoder

1. Click **Add protocol decoder** in the toolbar, and choose **I²C** from
   the list (type `i2c` to filter it).
2. Click the new decoder row's label to open its settings, and set **SCL**
   and **SDA** to the right channels.
3. The decoder row fills in with Start, Address, Data, ACK/NACK, and Stop.
   Zoom in to read the bytes.

If the decoder shows nonsense or nothing at all, the channels are swapped.

### 5. Read the transactions

Work through questions 3–10. PulseView's **ruler** (click and drag in the
time scale at the top) measures time between two points.

## What to look for

**The signals (step 3)**

1. One channel toggles in a regular pattern during every burst; the other
   changes less regularly. Which is SCL and which is SDA?
2. What's the clock frequency? (Measure one clock period.)

**The bus (step 4)**

3. Which 7-bit addresses appear? Using the datasheets, which part is at each one?
4. Most transactions start with a short write, then a repeated START and a
   read. Why write before reading? What does the written byte mean?

**The EEPROM's first read**

5. The first read returns 32 bytes. Decode them. You should find: a 2-byte
   ASCII magic, a version number, a flags byte, a serial number, a MAC address,
   a signed 16-bit temperature offset in hundredths of a degree, a 4-byte
   counter, filler, and a last byte that checks the rest.

**The sensor**

6. What temperature does the LM75B report? Use its datasheet's description of
   the temperature register.

**The second EEPROM read**

7. What's stored at EEPROM address 0x30? Why is this a problem for the device's
   security?

**The write**

8. The microcontroller writes to the EEPROM. Where, how many bytes, and what
   changed? Why does a write that starts at that address hold exactly that
   many bytes? (Look up "page write" in the datasheet.)
9. After the write, the EEPROM refuses its own address three times before it
   answers. What's going on, and roughly how long did it take? Compare that
   with the datasheet's maximum.
10. What does the last transaction confirm?

<details>
<summary>Hints</summary>

- 1: The clock is driven by the microcontroller and ticks nine times per byte.
- 3: The decoder shows 7-bit addresses. EEPROMs in the 24xx family answer
  to `1010xxx`; LM75-type sensors to `1001xxx`.
- 4: The datasheets call this a "random read". The first byte after the
  address in a write sets the chip's internal address pointer.
- 5: Multi-byte numbers here are little-endian. The MAC address starts with
  `02`. The last byte is the XOR of the 31 before it.
- 6: The LM75B's temperature is 11 bits, left-aligned in two bytes, at
  0.125 °C per step.
- 9: The datasheet's section on write operations explains "acknowledge polling".

</details>

**Stretch goals**

- Stack the **24xx EEPROM** decoder on top of the I²C decoder (in the
  decoder's settings, add a stacked decoder). Which of its chip choices
  matches a 256-byte EEPROM with an 8-byte page? It also reports one
  transaction that isn't from the EEPROM; which one, and how does stacking
  an **I²C filter** decoder in between fix it?
- Stack the **LM75** decoder too. Does its temperature agree with your answer
  to question 6? If not, which is right, and why?
- Check the record's last byte: XOR the first 31 bytes, before and after the write.
- Write your own decoder: the `.sr` file is a ZIP with a text `metadata` file
  and raw samples, one byte per sample.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| The decoder row is empty or full of errors | SCL and SDA are swapped in the decoder settings |
| PulseView won't open the `.sr` file | Import `boot-i2c.vcd` instead (**File → Import**, VCD format) |
| Everything is a thin line | Zoom in with the mouse wheel, or use **Zoom to Fit** in the toolbar |
| PulseView won't start on macOS | Right-click the app → **Open** the first time; on Apple Silicon, install Rosetta when asked |

## Files

| File | Purpose |
| --- | --- |
| `boot-i2c.sr` | The capture, as a sigrok session (2 channels, 2 MHz) |
| `boot-i2c.vcd` | The same capture as a Value Change Dump, for import |
| `solution/` | Spoilers: answers, a Python decoder, and the capture generator |
