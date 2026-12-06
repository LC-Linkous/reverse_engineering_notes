# AVR Firmware Extraction

Read the flash memory off an AVR microcontroller you own, convert it between
formats, and disassemble it into assembly you can read.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Firmware ([README](../../README.md#firmware)) |
| **Gear** | Two Arduino Uno-class boards (one programmer, one target), jumper wires, a 10 µF capacitor |
| **Software** | Arduino IDE (for `avrdude` and `avr-objdump`), Python 3, `intelhex` |
| **Time** | About an hour, most of it finding your tools and wiring |

> **Scope.** Only read firmware from microcontrollers you own or are
> authorized to work on. This demo reads; it does not modify the target.

## What you will learn

- How an ISP (in-system programming) connection reaches a chip's flash
- What Intel HEX and raw binary firmware images are, and how they differ
- How a disassembler turns bytes back into instructions, and what it can't recover
- Where Arduino keeps its toolchain, and how to drive those tools from a script

## What you need

### Hardware

- A computer with a free USB port
- **Two** Arduino Uno-class boards (ATmega328P). One becomes the programmer;
  the other is the target whose firmware you read.
- A USB cable for the programmer board (the target is powered through the wiring)
- Six jumper wires
- One 10 µF electrolytic capacitor

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| Arduino IDE | 2.x (1.8 also works) | [arduino.cc/en/software](https://www.arduino.cc/en/software). Provides `avrdude` and `avr-objdump` |
| `intelhex` | 2.3 or newer | Installed in step 2 from `requirements.txt` |

### Before you start

- The target board should have a sketch on it; anything works, even Blink.
- If you haven't used a serial port from Python before, the
  [serial-monitoring](../serial-monitoring/) demo is a gentle warm-up.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/avr-firmware-extract
```

### 2. Install the Python dependency

A virtual environment is optional but keeps things tidy:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate        # macOS / Linux
pip install -r requirements.txt
```

### 3. Find `avrdude` and `avr-objdump`

Both ship with the Arduino IDE's AVR core. Finding them is part of the
exercise, which is why the scripts' defaults are placeholders. Common
locations:

| Install | Where to look |
| --- | --- |
| Windows, Arduino IDE 2.x or 1.8 (installer) | `C:\Users\<you>\AppData\Local\Arduino15\packages\arduino\tools\` |
| Windows, Microsoft Store install | `C:\Users\<you>\Documents\ArduinoData\packages\arduino\tools\` |
| macOS | `~/Library/Arduino15/packages/arduino/tools/` |
| Linux | `~/.arduino15/packages/arduino/tools/`, or your package manager's `avrdude` / `avr-binutils` |

Inside `tools/`, `avrdude/<version>/bin/` has `avrdude` (and `etc/avrdude.conf`),
and `avr-gcc/<version>/bin/` has `avr-objdump`. Write the three paths down;
you'll pass them to the scripts. If the tools are on your `PATH`, you can pass
`avrdude` and `avr-objdump` instead of full paths.

### 4. Turn one board into a programmer

1. Plug in the board that will be the programmer (only that one).
2. In the Arduino IDE, open **File → Examples → 11.ArduinoISP → ArduinoISP**.
3. Select **Tools → Board → Arduino Uno** and the board's port, then upload.
4. Note the port name (for example `COM5` or `/dev/ttyACM0`); you'll need it in step 6.

### 5. Wire the programmer to the target

Unplug USB first. Then:

| Programmer | Target | Signal |
| --- | --- | --- |
| D10 | RESET | Reset |
| D11 | D11 | MOSI |
| D12 | D12 | MISO |
| D13 | D13 | SCK |
| 5V | 5V | Power |
| GND | GND | Ground |

Put the 10 µF capacitor between the programmer's **RESET and GND** (negative
leg to GND). It stops the programmer from resetting itself when the script
opens the serial port. Plug the programmer back in; the target powers up
through the 5V wire.

### 6. Read the flash

```
python extract_flash.py --port COM5 --avrdude <path-to-avrdude> --config <path-to-avrdude.conf>
```

The defaults assume an ATmega328P (`-p m328p`) behind ArduinoISP (`stk500v1`
at 19200 baud). avrdude prints its progress; when it finishes you should see
`Firmware successfully extracted to firmware.hex`.

### 7. Convert HEX to binary

```
python hex_to_bin.py
```

Expected: `Converted firmware.hex -> firmware.bin`.

### 8. Disassemble

Either or both:

```
python disassemble.py --objdump <path-to-avr-objdump>
python annotate.py --objdump <path-to-avr-objdump> --arduino
```

`disassemble.py` writes `firmware.asm` and prints its first 50 lines.
`annotate.py` writes `firmware_annotated.asm`, with plain-English comments
from `annotations.py`, and prints its first 100 lines. `--arduino` adds hints
for Arduino-specific patterns and marks `setup()` and `loop()`.

Every script takes `--help` for the full list of options.

## What to look for

**Reading the chip (step 6)**

1. avrdude prints a **device signature** before it reads. What is it, and
   which chip does the datasheet say it belongs to?
2. How big is `firmware.bin` compared with the chip's 32 KB of flash? Look at
   the last few kilobytes in a hex viewer. What's there, and why isn't the
   file smaller?

**The file formats (step 7)**

3. Open `firmware.hex` in a text editor. Decode one line by hand: what are the
   byte count, address, record type, data, and the last byte? What does the
   very last line mean?
4. Open `firmware.bin` in a hex viewer. It holds the same program as the HEX
   file. What did the conversion throw away?

**The program (step 8)**

5. The listing starts with a block of `jmp` instructions. How many are there,
   what is this block called, and which entry runs first after a reset?
6. Follow that first jump. What does the code do before it reaches your
   sketch? (Look for memory being zeroed or copied.)
7. Compare `firmware.asm` with `firmware_annotated.asm`. Find `setup()` and
   `loop()`. If the target runs Blink, which instructions turn the LED on and
   off, and where is the delay?
8. Run `strings` on `firmware.bin` (or search the hex view for text). If the
   sketch prints anything over `Serial`, its text is here. Why?

**Protecting it**

9. Read the chip's **lock bits** with
   `avrdude ... -U lock:r:-:h` (same options as `extract_flash.py`). What would
   a manufacturer set them to, and what would this demo read then?

<details>
<summary>Hints</summary>

- 1: Section "Signature Bytes" in the ATmega328P datasheet.
- 2: avrdude leaves trailing `0xFF` bytes (erased flash) out of the file, so
  the file ends at the last byte that isn't `0xFF`. What lives at the top of an
  Uno's flash?
- 3: Intel HEX lines look like `:LLAAAATT[data]CC`.
- 5: The ATmega328P has 26 interrupt vectors, each one `jmp` (4 bytes).
- 8: String constants are stored in flash with the program.

</details>

**Stretch goals**

- Export the compiled sketch from the Arduino IDE (**Sketch → Export Compiled
  Binary**) and compare it byte for byte with what you extracted.
- Add a pattern to `annotations.py` for something you recognized by hand.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `avrdude: stk500_getsync(): not in sync` | Wrong port, ArduinoISP not uploaded, or the reset capacitor is missing |
| `Device signature = 0x000000` | Wiring problem; check RESET and the SPI pins |
| Image is all `0xFF` or empty | The chip's lock bits disable readback, or nothing has been programmed |
| Script stops with "path is still a placeholder" | Pass `--avrdude` / `--objdump`, or edit the default at the top of the script |

## Files

| File | Step |
| --- | --- |
| `extract_flash.py` | 1: read flash to Intel HEX with `avrdude` |
| `hex_to_bin.py` | 2: convert Intel HEX to a raw binary |
| `disassemble.py` | 3: disassemble the raw binary |
| `annotate.py` | 3 (alternative): disassemble the HEX and add comments |
| `annotations.py` | The comment patterns `annotate.py` uses |
| `requirements.txt` | Python dependency (`intelhex`) |
| `solution/README.md` | Spoilers: expected results and answers |
