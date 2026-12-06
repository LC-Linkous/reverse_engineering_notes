# Serial Monitoring

Three small, self-contained Python serial monitors — the everyday glue for
watching what a device says over UART/serial. Useful on their own, and handy
alongside the other demos (catching an Arduino's output, reading a boot log,
figuring out which port a device is on).

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis ([README](../../README.md#signal-analysis)) |
| **Gear** | A USB-serial device (an Arduino or a USB-TTL adapter) |
| **Software** | Python 3 with pyserial |
| **Time** | 20–30 minutes |

> **Scope.** Point these at devices you own or are authorized to work with.
> They only *read* serial output; they don't transmit.

## What you will learn

- How a USB-serial device shows up on each operating system, and how to tell which port is which
- How to identify the USB-serial chip from its USB vendor and product IDs
- What a wrong baud rate looks like, and how to find the right one
- Why opening a port can reset a board, and why only one program can hold a port

## What you need

### Hardware

- A computer with a free USB port
- A device that prints over serial, and a way to connect it:
  - an Arduino (or similar board) running any sketch that uses `Serial.println`,
    connected by its USB cable, **or**
  - a USB-TTL serial adapter wired to a device's UART pins (GND, TX → adapter RX)

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| `pyserial` | 3.5 or newer | Installed in step 2 from `requirements.txt` |
| Adapter driver | Depends on the chip | Only if the device doesn't show up as a port (FTDI, CP210x, and CH340 adapters each have their own) |

Serial **port names are machine-specific**: `COM5` on Windows,
`/dev/ttyUSB0` or `/dev/ttyACM0` on Linux, `/dev/tty.usbserial-XXXX` on macOS.
On Linux, your user may need to be in the `dialout` group to open serial
ports (`sudo usermod -aG dialout $USER`, then log out and back in).

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/serial-monitoring
```

### 2. Install the dependency

```
pip install -r requirements.txt
```

### 3. Connect the device and find its port

Plug the device in, then scan:

```
python loopCOM.py
```

It lists every serial port, reports which ones have data waiting, and starts
monitoring the first active one. Note the port name it found. Close anything
else that might be holding the port open, such as the Arduino IDE's Serial
Monitor.

### 4. Watch the port

```
python readCOM.py --port COM5
```

Each line the device prints appears in the terminal. If the device uses a
different speed, add `--baud 115200` (or whatever it uses). Press **Ctrl-C**
to stop.

### 5. Optional: watch two ports at once

For a board with two serial outputs (for example hardware `Serial` plus a
`SoftwareSerial` on a second adapter):

```
python twoCOM.py --port1 COM5 --port2 COM26
```

Each line is labeled with the port it came from. The
[flash-with-ttl-cable](../flash-with-ttl-cable/) demo sets up exactly this.

## The three scripts

| Script | Use it when… | Example |
| ------ | ------------ | ------- |
| `readCOM.py` | you want to watch **one** port | `python readCOM.py --port COM5` |
| `twoCOM.py` | a board exposes **two** streams (e.g. hardware `Serial` over USB **and** a `SoftwareSerial`), and you want both, labeled | `python twoCOM.py --port1 COM5 --port2 COM26` |
| `loopCOM.py` | you **don't know the port** — it scans every port, reports which have data, and monitors the first active one | `python loopCOM.py` |

All three take `--baud` (default `9600`) and stop on `Ctrl-C`. Run any of them
with `--help` for the full options.

## Notes

- `readCOM.py` and `twoCOM.py` decode with `errors="replace"`, so a stray
  non-UTF-8 byte (common when the baud rate is wrong, or during a garbled boot
  banner) won't crash the monitor — you'll just see a replacement character.
- If you see nothing, the usual culprits are the wrong port or the wrong baud
  rate. `loopCOM.py` helps with the first; try common bauds (9600, 115200) for
  the second.

## What to look for

1. Run `python -m serial.tools.list_ports -v`. Besides the port name, it
   prints a description and a hardware ID with `VID:PID`. Look up your
   device's VID:PID. Which USB-serial chip is on it?
2. Start `readCOM.py` on an Arduino Uno (or a board with auto-reset). What's
   the first thing it prints? Did the board restart? Why?
3. Run `readCOM.py` with the wrong `--baud` (try `115200` on a `9600`
   device). What do you see? How would you find the right rate on a device
   whose rate you don't know?
4. Open the port in the Arduino IDE's Serial Monitor, then run `readCOM.py`
   on the same port. What happens, and why?
5. `loopCOM.py` can report "No data detected" on a port that's working. When?
   (Read `scan_ports()` in `loopCOM.py`.)
6. Some devices print a prompt with no newline, such as `Password: `. How does
   `readCOM.py` show it, and why the delay? (Read how it reads lines.)
7. `readCOM.py` decodes with `errors="replace"`, `loopCOM.py` with
   `errors="ignore"`. Which is better when you're reverse engineering, and why?

<details>
<summary>Hints</summary>

- 1: Common ones: `1A86:7523`, `0403:6001`, `10C4:EA60`, `2341:0043`.
- 2: Look up the Arduino's "auto-reset" and the DTR line.
- 3: At 9600 baud, one bit lasts about 104 µs.
- 5: How long does it listen on each port?
- 6: `timeout=1` when the port is opened.

</details>

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| No port appears at all | A charge-only USB cable (no data wires), or a missing driver for the adapter's chip |
| `Permission denied` on Linux | Your user isn't in the `dialout` group (see step 3's note) |
| `Access is denied` / `could not open port` / `Resource busy` | Another program (the IDE's Serial Monitor, another script) has the port open |
| Nothing printed | Wrong port, the device isn't printing, or TX and RX are swapped on an adapter |
| Garbled characters | Wrong baud rate |

## Files

| File | Purpose |
| --- | --- |
| `readCOM.py` | Watch one port |
| `twoCOM.py` | Watch two ports at once, labeled |
| `loopCOM.py` | Scan every port for data, then watch the first active one |
| `requirements.txt` | Python dependency (`pyserial`) |
| `solution/README.md` | Spoilers: answers |

_Based on course materials for the reverse-engineering elective. Code is licensed under GPL-2.0 (see the repo [LICENSE](../../LICENSE))._