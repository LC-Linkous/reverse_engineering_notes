# BenchLink Format (Answer Key)

BenchLink is invented for this exercise. A bench sensor (the **device**)
opens a TCP connection to a **collector** on port **50555** and streams
readings. All multi-byte fields are **big-endian**.

## Frame

| Offset | Size | Field | Notes |
| --- | --- | --- | --- |
| 0 | 2 | Magic | ASCII `BL` (`42 4c`) |
| 2 | 1 | Version | `01` |
| 3 | 1 | Message type | Table below |
| 4 | 2 | Sequence | Each direction counts on its own, starting at 1. A resent frame keeps its number. |
| 6 | 2 | Length | Payload bytes only |
| 8 | n | Payload | Depends on type |
| 8+n | 1 | Checksum | Sum of every earlier byte of the frame, mod 256 |

## Message types

| Type | Name | Direction | Payload |
| --- | --- | --- | --- |
| `01` | HELLO | device → collector | 1-byte name length, ASCII device id, firmware major, firmware minor |
| `02` | WELCOME | collector → device | 4-byte session id |
| `10` | READING | device → collector | sensor id (1), temperature (2, **signed**, 0.01 °C), humidity (2, 0.01 %), battery (2, mV) |
| `20` | CONFIG | collector → device | reporting interval (2, seconds) |
| `7D` | NAK | collector → device | sequence number of the rejected frame (2) |
| `7E` | BYE | device → collector | none |
| `7F` | ACK | either | sequence number being acknowledged (2) |

## The session in `capture.pcap`

1. TCP handshake, device `192.168.50.23` → collector `192.168.50.10:50555`.
2. HELLO: device `BENCH-07`, firmware 2.3.
3. WELCOME with a session id, then CONFIG setting a 5-second interval; the
   device ACKs the CONFIG.
4. Ten rounds, five seconds apart. Each round has a READING from sensor 1
   (room, about 21.5 °C) and sensor 2 (freezer, about −18 °C), and the
   collector ACKs each one.
5. Round 4: the sensor 1 reading (seq 9) goes out with a bad checksum. The
   collector sends a NAK for seq 9, and the device resends the same frame,
   which gets an ACK.
6. Round 6: both readings (seq 13 and 14) travel in **one TCP segment**.
7. BYE, an ACK, and the TCP close.

## Answers to the README questions

1. The device (`.23`) sends the SYN; the protocol uses TCP port 50555.
2. Every frame starts `42 4c 01`: magic `BL`, then version 1.
3. `01 02 10 20 7d 7e 7f`, as in the table above.
4. Bytes 4–5. Each side has its own counter.
5. Bytes 6–7 hold the payload length. Frame size = 8 + length + 1.
6. `08` is the name length, then `BENCH-07`, then `02 03` (firmware 2.3).
7. Sensor id, signed temperature in hundredths of a degree, humidity in
   hundredths of a percent, battery in millivolts. Sensor 2's temperature
   bytes (`f8 f3`, for example) are negative.
8. The rejected copy and the resend are identical except for the last byte,
   so the last byte checks the rest of the frame. It's the low byte of the sum
   of all earlier bytes.
9. Two complete READING frames back to back. A decoder has to treat each
   direction as a byte stream and split it using the length field. Splitting
   per TCP segment breaks here, and on real networks it breaks often.
