# pyserial

The standard Python library for serial ports, plus two handy command-line
tools: a port lister and a minimal terminal.

| | |
| --- | --- |
| **Category** | [General Tools](../../README.md#general-tools) (serial) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS, Linux |
| **Official docs** | [pyserial.readthedocs.io](https://pyserial.readthedocs.io/) |

## Install

```
pip install pyserial
```

## First commands

```
python -m serial.tools.list_ports -v           # every port, with description and USB VID:PID
python -m serial.tools.miniterm COM5 9600      # a simple terminal (Ctrl-] to quit)
```

In a script:

```python
import serial

with serial.Serial("COM5", 9600, timeout=1) as port:   # or /dev/ttyUSB0
    while True:
        line = port.readline()                          # returns at \n or after the timeout
        if line:
            print(line.decode("utf-8", errors="replace").rstrip())
```

## Common problems

| Symptom | Fix |
| --- | --- |
| `could not open port` / `Access is denied` / `Resource busy` | Another program has the port open (an IDE's serial monitor, another script) |
| `Permission denied` on Linux | Add your user to the `dialout` group, then log out and back in |
| Garbled text | Wrong baud rate |
| No port listed | Charge-only USB cable, or a missing driver for the adapter's chip |
| The board restarts when the port opens | Auto-reset through DTR (normal on Arduinos) |

## Used in

- [serial-monitoring](../../src/serial-monitoring/), [flash-with-ttl-cable](../../src/flash-with-ttl-cable/), [avr-firmware-extract](../../src/avr-firmware-extract/)
