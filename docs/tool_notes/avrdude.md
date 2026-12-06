# avrdude

Reads and writes the memories of AVR microcontrollers (flash, EEPROM,
fuses, lock bits) through a programmer: a USB ISP, an Arduino running
ArduinoISP, or a bootloader.

| | |
| --- | --- |
| **Category** | [Firmware Tools](../../README.md#firmware-tools) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS, Linux |
| **Official docs** | [github.com/avrdudes/avrdude](https://github.com/avrdudes/avrdude) |

## Install

It comes with the Arduino IDE's AVR board package; the
[avr-firmware-extract](../../src/avr-firmware-extract/) README shows where.
On Linux it's also `sudo apt install avrdude`; on macOS, `brew install avrdude`.

## First commands

The options are: config file (`-C`), programmer type (`-c`), chip (`-p`),
port (`-P`), baud (`-b`), and one or more memory operations (`-U`).

```
avrdude -C avrdude.conf -c stk500v1 -p m328p -P COM5 -b 19200                         # connect and print the signature
avrdude -C avrdude.conf -c stk500v1 -p m328p -P COM5 -b 19200 -U flash:r:firmware.hex:i   # read flash to Intel HEX
avrdude -C avrdude.conf -c stk500v1 -p m328p -P COM5 -b 19200 -U lock:r:-:h               # print the lock bits
avrdude -C avrdude.conf -c stk500v1 -p m328p -P COM5 -b 19200 -U eeprom:r:eeprom.hex:i    # read the EEPROM
```

In `-U memory:op:file:format`, `op` is `r` (read), `w` (write), or `v`
(verify), and `format` is `i` (Intel HEX), `r` (raw binary), or `h` (hex
text); a file of `-` means the screen. `stk500v1` at 19200 baud is the
ArduinoISP sketch.

## Common problems

| Symptom | Fix |
| --- | --- |
| `stk500_getsync(): not in sync` | Wrong port, the programmer sketch isn't loaded, or the programmer resets itself (add the 10 µF capacitor on its RESET) |
| `Device signature = 0x000000` or `0xffffff` | Wiring: check RESET, MOSI, MISO, SCK, and ground |
| "Expected signature for ATmega328P is …" | The chip is a different one (a plain ATmega328 is `0x1E9514`); use the right `-p`. Don't force it with `-F` |
| Reads back all `0xFF` or nonsense | Lock bits prevent reading |

## Used in

- [avr-firmware-extract](../../src/avr-firmware-extract/)
