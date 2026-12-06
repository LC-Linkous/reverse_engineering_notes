# Flash with a USB-TTL Cable

Program a board that has no USB port of its own using a USB-to-TTL serial
cable, then watch two serial streams from it at once.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis / Firmware ([README](../../README.md#hardware-analysis)) |
| **Gear** | An ATmega328P board without onboard USB (an Arduino Pro Mini, for example), two USB-TTL adapters, jumper wires |
| **Software** | Arduino IDE, Python 3 with the [serial-monitoring](../serial-monitoring/) scripts |
| **Time** | About 30 minutes |

> **Scope.** Use boards you own. Match the adapter's logic level to the board
> (3.3 V or 5 V) before connecting power.

## What you will learn

- How a bootloader takes new firmware over a plain UART
- Why TX and RX cross over between two devices
- How the DTR line resets the board so the bootloader can start
- How one board can expose two serial streams: the hardware UART and a
  software-defined one

## What you need

### Hardware

- A computer with two free USB ports (or a USB hub)
- An ATmega328P board **without** onboard USB, such as an Arduino Pro Mini
  (5 V / 16 MHz or 3.3 V / 8 MHz). Many are sold with header pins unsoldered;
  solder them on first.
- **Two** USB-TTL serial adapters (FT232RL, CP2102, or CH340 based). The first
  one needs a **DTR** pin for automatic reset; the second only needs RX and GND.
- A USB cable for each adapter
- About eight jumper wires

### Software

| What | Version | Get it |
| --- | --- | --- |
| Arduino IDE | 2.x (1.8 also works) | [arduino.cc/en/software](https://www.arduino.cc/en/software) |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| `pyserial` | 3.5 or newer | Installed in step 2 from the serial-monitoring demo's `requirements.txt` |
| Adapter driver | Depends on the chip | Only if the adapter doesn't show up as a port: [FTDI VCP](https://ftdichip.com/drivers/vcp-drivers/), [Silicon Labs CP210x](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers), or the CH340 driver from the adapter's seller |

### Before you start

- Check your adapter's logic level. Use a 3.3 V adapter (or set its jumper)
  for a 3.3 V board, and 5 V for a 5 V board.
- This demo uses [`twoCOM.py`](../serial-monitoring/twoCOM.py) from the
  serial-monitoring demo, which is in the same download.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/flash-with-ttl-cable
```

### 2. Install the Python dependency

```
pip install -r ../serial-monitoring/requirements.txt
```

### 3. Wire the programming adapter

With nothing plugged into USB:

| USB-TTL adapter | Board | Notes |
| --- | --- | --- |
| GND | GND | Common ground first |
| VCC | VCC | The adapter powers the board; match 3.3 V / 5 V |
| TX | RX (D0) | TX crosses to RX |
| RX | TX (D1) | RX crosses to TX |
| DTR | DTR / GRN | Auto-reset for upload; without it, press reset as the upload starts |

Plug the adapter into the computer. The board's power LED should light.

### 4. Upload the sketch

1. Open `arduino_code/serialMonitorTest/serialMonitorTest.ino` in the Arduino IDE.
2. Select the board. For a Pro Mini: **Tools → Board → Arduino AVR Boards →
   Arduino Pro or Pro Mini**, then **Tools → Processor** to match your board's
   voltage and speed.
3. Select the adapter's port under **Tools → Port**.
4. Click **Upload**. The adapter's TX/RX lights flicker while the bootloader
   takes the new firmware, and the IDE reports **Done uploading**.

### 5. Wire the second adapter (software serial)

The sketch runs a second serial port in software on pins D2 (RX) and D3 (TX).
Leave the first adapter connected, and add:

| Second USB-TTL adapter | Board |
| --- | --- |
| GND | GND |
| RX | D3 (software TX) |

Plug the second adapter in. Don't connect its VCC; the board is already powered.

### 6. Find both port names

In the Arduino IDE, **Tools → Port** lists both adapters; unplug one and see
which entry disappears. You can also run `python ../serial-monitoring/loopCOM.py`,
which lists every port and checks each for data. It listens on each port for
about a second, and this sketch only prints every 2¼ seconds, so it may report
"No data detected" on a port that's working; run it again if so. Close the
IDE's Serial Monitor if it's open; only one program can hold a port at a time.

### 7. Watch both streams

```
python ../serial-monitoring/twoCOM.py --port1 <first adapter> --port2 <second adapter>
```

Expected output: a pair of lines about every 2¼ seconds (both streams at 9600 baud):

```
COM5: This is Serial via TTL flash
COM26: This is Serial1 via TTL flash
```

Press **Ctrl-C** to stop.

## What to look for

**Uploading (steps 3–4)**

1. Why does TX on the adapter go to RX on the board, and not TX to TX?
2. What does the DTR line do during an upload? Disconnect it and upload again:
   what do you now have to do by hand, and when?
3. Swap TX and RX on purpose and try to upload. What error does the IDE give,
   and what does it tell you about where the upload failed?

**Two streams (steps 5–7)**

4. The sketch prints on two serial ports. Which one is built into the chip,
   and which one is made in software? What does that cost the chip?
5. Why does the second adapter only need two wires (GND and RX)?
6. Change one stream's baud rate in the sketch but not in `twoCOM.py`. What
   does the output look like? Why that, and not nothing at all?
7. Open a monitor on the first adapter after uploading. Does the board restart
   when you connect? Now try the same on the second adapter. Why the difference?

<details>
<summary>Hints</summary>

- 1: Each side's TX is its output; outputs connect to inputs.
- 2: The bootloader only listens for a short time after a reset.
- 6: The receiver still sees start and stop bits, just at the wrong spacing.
- 7: Only one adapter has its DTR line connected.

</details>

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `avrdude: stk500_recv(): programmer is not responding` | TX/RX not crossed, wrong port, or no reset (check DTR) |
| Nothing on the second port | Adapter RX not on D3, or no shared ground |
| Garbled characters | Baud mismatch; both streams use 9600 |

## Files

| File | Purpose |
| --- | --- |
| `arduino_code/serialMonitorTest/serialMonitorTest.ino` | Prints a line on the hardware UART and another on software serial (D2/D3) |
| `solution/README.md` | Spoilers: answers |
