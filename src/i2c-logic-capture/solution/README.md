# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `decode_i2c.py` | I2C decoder in plain Python: reads the `.sr` file and prints each transaction with a timestamp |
| `make_capture.py` | Generates `../boot-i2c.sr` and `../boot-i2c.vcd` |

## The transactions

From `python decode_i2c.py` (`S` = START, `Sr` = repeated START, `P` = STOP):

| Time | Transaction | Meaning |
| --- | --- | --- |
| 0.40 ms | `S [0x50 W] 00 Sr [0x50 R]` + 32 bytes `P` | Random read of the config record at EEPROM 0x00 |
| 3.84 ms | `S [0x48 W] 00 Sr [0x48 R] 19 60 P` | LM75B temperature register |
| 4.57 ms | `S [0x50 W] 30 Sr [0x50 R]` + 16 bytes `P` | Random read at EEPROM 0x30 |
| 6.62 ms | `S [0x50 W] 18 A3 04 00 00 FF FF FF 04 P` | Page write of 8 bytes at 0x18 |
| 8.44, 9.45, 10.46 ms | `S [0x50 W] (NAK) P` | Acknowledge polling during the write cycle |
| 11.47 ms | `S [0x50 W] 18 Sr [0x50 R] A3 04 00 00 P` | Read back the counter |

## Answers

1. **D1 is SCL, D0 is SDA.** D1 makes nine evenly spaced pulses per byte;
   D0 changes only between them.
2. One clock period is 10 µs: **100 kHz** (I2C standard mode).
3. **0x50**: the 24LC02B. The datasheet's control byte is `1010` + three
   address bits + R/W, so `1010000` = 0x50. **0x48**: the LM75B. Its address
   is `1001` + the A2–A0 pins, so 0x48 with all three tied low.
4. A random read. The write's data byte sets the chip's internal address
   pointer (the EEPROM's word address, or the LM75B's register pointer:
   0x00 is the temperature register), and the read that follows starts there.
   The repeated START keeps another bus master from getting in between.
5. The config record:

   | Offset | Bytes | Meaning |
   | --- | --- | --- |
   | 0x00 | `42 43` | Magic `BC` |
   | 0x02 | `02` | Record version 2 |
   | 0x03 | `05` | Flags |
   | 0x04 | `42 43 32 2D 30 30 34 31 37 00` | Serial number `BC2-00417` |
   | 0x0E | `02 00 5E 10 04 17` | MAC address 02:00:5E:10:04:17 (the `02` marks it locally administered) |
   | 0x14 | `D6 FF` | −42, so a −0.42 °C temperature offset |
   | 0x16 | `00 00` | Reserved |
   | 0x18 | `A2 04 00 00` | Boot count 0x4A2 = **1186** |
   | 0x1C | `FF FF FF` | Unused |
   | 0x1F | `05` | XOR of bytes 0x00–0x1E |

6. `19 60` → 0x1960. The LM75B keeps 11 bits, left-aligned: 0x1960 >> 5 =
   203, and 203 × 0.125 = **25.375 °C**. (With the −0.42 offset from the
   EEPROM, the board would display about 24.96 °C.)
7. `SVC:7391` followed by zeros: a service code, stored unencrypted in a chip
   anyone can read with a clip and a logic analyzer, or by desoldering it.
   Secrets in external memory should be encrypted, or kept in the
   microcontroller.
8. Eight bytes at 0x18: the boot count goes from 1186 to **1187** (`A3 04 00 00`),
   the three unused bytes are rewritten as they were, and the checksum changes
   from `05` to `04`. The 24LC02B has an 8-byte page write buffer, and pages
   start at multiples of 8; 0x18 is one, so 0x18–0x1F is exactly one page.
   Writing past the end of a page wraps around to its start.
9. Acknowledge polling. After a page write, the EEPROM runs an internal write
   cycle and doesn't acknowledge its address until it's done. The
   microcontroller tries about once a millisecond. From the end of the write
   (7.53 ms) to the first acknowledged address (11.47 ms) is about **3.9 ms**,
   under the datasheet's 5 ms maximum.
10. The new boot count, 1187, was stored.

**Stretch: stacked decoders.** For the 24xx decoder, `generic` assumes a
128-byte part; `microchip_24aa02uid` and `siemens_slx_24c02` both match a
256-byte part with an 8-byte page. Its summary rows name each operation
("Sequential random read (addr=00, 32 bytes)", "Page write (addr=18, 8
bytes)", and "No reply from slave!" three times). Stacked straight on the
I²C decoder, it also reports the LM75B's read (`19 60`) as an EEPROM read,
because it doesn't check the address. Stacking **I²C filter** with address
`0x50` between the two removes it. On the command line:
`sigrok-cli -i boot-i2c.sr -P i2c:scl=D1:sda=D0,i2cfilter:address=0x50,eeprom24xx:chip=microchip_24aa02uid` The **LM75** decoder reports **25.0 °C**
for the sensor read, and it also prints made-up temperatures for the EEPROM
traffic. It assumes the original LM75's 9-bit format; the LM75B's extra bits
make it 25.375 °C. The datasheet is right and the decoder is out of date:
decoders are a help, not the last word.

## Rebuilding and variants

```
python make_capture.py
python make_capture.py --boot-count 41 --service-code 2604
```

The answers above change only in the boot count, the checksum, and the
service code; give each group different values if you like. The serial
number, MAC address, and temperature are set in `eeprom_image()` and `build()`.

## What was tested

Both files were decoded with sigrok-cli 0.7.2 (`-P i2c:scl=D1:sda=D0`), the
`.vcd` through sigrok's VCD importer, with identical results; swapping the
channels produces garbage, as it should. `decode_i2c.py` gives the same
bytes. The stacked `eeprom24xx` (with and without `i2cfilter`) and `lm75`
decoders were run as described above. The files haven't been opened in the PulseView GUI yet.
