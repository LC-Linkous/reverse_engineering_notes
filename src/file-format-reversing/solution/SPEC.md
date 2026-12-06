# .bcap format (reconstructed)

The layout of the made-up BenchLab `.bcap` capture format, as it would look
written up after reversing it. All multi-byte numbers are **little-endian**.
A file is: a fixed header, a channel table, the samples, and a 4-byte CRC.

## Header (48 bytes, offset 0)

| Offset | Size | Type | Field | Notes |
| --- | --- | --- | --- | --- |
| 0x00 | 4 | char[4] | magic | `BCAP` |
| 0x04 | 2 | uint16 | version | 2 |
| 0x06 | 2 | uint16 | flags | bit 0 = calibrated, bit 1 = event marking; other bits 0 |
| 0x08 | 2 | uint16 | channel_count | number of channels, N |
| 0x0A | 2 | uint16 | reserved | 0 |
| 0x0C | 4 | uint32 | sample_rate_hz | samples per second |
| 0x10 | 4 | uint32 | sample_count | number of rows, M |
| 0x14 | 8 | uint64 | start_time | capture start, microseconds since the Unix epoch (UTC) |
| 0x1C | 16 | char[16] | device | device name, ASCII, null-padded |
| 0x2C | 4 | uint32 | reserved | 0 |

## Channel table (12 bytes × N, offset 0x30)

One entry per channel, in order.

| Offset | Size | Type | Field | Notes |
| --- | --- | --- | --- | --- |
| +0 | 6 | char[6] | name | ASCII, null-padded (e.g. `CH1`, `TEMP`, `PROBE`) |
| +6 | 2 | uint16 | unit | 0 = V, 1 = A, 2 = degC, 3 = raw |
| +8 | 4 | float32 | scale | engineering value = raw_sample × scale |

## Samples (offset 0x30 + 12 × N)

`sample_count` rows. Each row is `channel_count` **int16** values, in channel
order (row-major). The engineering value of each is `raw × scale` for that
channel.

Row stride = 2 × N bytes. Total sample bytes = 2 × N × M.

## Footer (4 bytes, at the end)

| Size | Type | Field | Notes |
| --- | --- | --- | --- |
| 4 | uint32 | crc32 | CRC-32 (zlib / IEEE 802.3) over every byte from offset 0 up to, but not including, this field |

## File size

```
48  +  12 × channel_count  +  2 × channel_count × sample_count  +  4
```

## Worked example: `capture_01.bcap`

```
42 43 41 50  02 00  01 00  02 00  00 00   BCAP, v2, flags=1 (calibrated), 2 channels, reserved
e8 03 00 00                               sample_rate = 1000 Hz
32 00 00 00                               sample_count = 50
00 40 1e 18 24 0a 06 00                   start_time = 1700000000000000 us = 2023-11-14 22:13:20 UTC
42 4c 2d 32 30 34 00 ...                  device = "BL-204"
00 00 00 00                               reserved
43 48 31 00 00 00  00 00  6f 12 83 3a     channel 0: "CH1", unit 0 (V), scale 0.001
43 48 32 00 00 00  00 00  6f 12 83 3a     channel 1: "CH2", unit 0 (V), scale 0.001
72 06 ...                                 samples: int16 pairs; 0x0672 = 1650 -> 1.650 V
...
<last 4 bytes>                            crc32 of everything above
```
