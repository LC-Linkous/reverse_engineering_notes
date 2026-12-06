# PulseView and sigrok-cli

PulseView shows logic analyzer captures and decodes them with sigrok's
protocol decoders (I2C, SPI, UART, CAN, and many more). `sigrok-cli` does
the same from the command line.

| | |
| --- | --- |
| **Category** | [Signal & Bus Analysis Tools](../../README.md#signal--bus-analysis-tools) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS (Intel build; Rosetta on Apple Silicon), Linux |
| **Official docs** | [sigrok.org/wiki/PulseView](https://sigrok.org/wiki/PulseView), [sigrok-cli](https://sigrok.org/wiki/Sigrok-cli) |

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#pulseview).

## First steps

In PulseView:

1. **File → Open** a `.sr` session, or **File → Import** another format
   (such as VCD).
2. Zoom with the mouse wheel; **Zoom to Fit** shows the whole capture.
3. **Add protocol decoder** → pick one (type to filter), then click the
   decoder's row name to assign its channels.
4. To decode a protocol carried on another one (an EEPROM over I2C, say),
   open the decoder's settings and stack a second decoder on it.

The same from the command line:

```
sigrok-cli -i capture.sr --show                          # channels, sample rate
sigrok-cli -L                                            # list every decoder
sigrok-cli -i capture.sr -P i2c:scl=D1:sda=D0            # decode
sigrok-cli -i capture.sr -P i2c:scl=D1:sda=D0 -A i2c=data-read   # only some annotations
sigrok-cli -I vcd -i capture.vcd -P i2c:scl=D1:sda=D0    # from a VCD file
```

## Common problems

| Symptom | Fix |
| --- | --- |
| Decoder row empty or full of errors | Channels assigned to the wrong roles (SCL/SDA swapped, for example) |
| Decoded bytes are wrong or missing | Sample rate too low; sample at least 4× (better 10×) the bus's bit rate |
| A stacked decoder reports traffic from the wrong chip | Stack an address filter (such as **I²C filter**) between the bus decoder and the chip decoder |
| A chip decoder disagrees with the datasheet | Decoders make assumptions (word size, chip variant); the datasheet wins |

## Used in

- [i2c-logic-capture](../../src/i2c-logic-capture/)
- [uart-baud-hunt](../../src/uart-baud-hunt/)
- [spi-flash-dump](../../src/spi-flash-dump/)
