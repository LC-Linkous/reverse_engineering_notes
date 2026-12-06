# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `decode_adv.py` | Decodes every device: types, formats, the band's readings, the lock's state, the phone's addresses |
| `make_capture.py` | Generates `../lab-walk.pcapng` (pure Python; the device list is in its docstring) |

## Answers

1. **Eight addresses, five devices.** Four of the addresses are one phone.

   | Address | Device |
   | --- | --- |
   | c4:7d:a2:19:5e:03 | Door beacon (iBeacon) |
   | d9:44:0b:7e:21:c8 | Room tag (Eddystone-URL) |
   | f3:1a:6c:90:7a:2c | BenchFit 7A2C fitness band |
   | e2:58:b1:04:3d:f7 | BenchLock Front |
   | 5b:21:…, 4e:93:…, 71:c6:…, 62:0f:… | One phone, changing address every 15 s |

2. ADV_IND (connectable: the band, the lock, the phone), ADV_NONCONN_IND
   (the two beacons, which only broadcast), and SCAN_REQ/SCAN_RSP (the phone
   asking the lock for more).
3. First byte `11xxxxxx` (C4, D9, F3, E2) is **random static**: random, but
   fixed until a power cycle or a reset. `01xxxxxx` (5B, 4E, 71, 62) is
   **resolvable private**: it changes, and only a device that holds the
   phone's Identity Resolving Key (IRK), one it has paired with, can tell
   they belong together. There are no non-resolvable private addresses
   (`00xxxxxx`) and no public ones (the TxAdd bit is set on every packet).
4. Door beacon and band about every **1 s**, room tag every **0.5 s**, lock
   every **0.3 s**, phone every **0.2 s**. Each interval also has 0–10 ms of
   random extra delay (advDelay), so devices don't keep colliding. A beacon on
   a coin cell wants to last a year, so it advertises slowly; a lock wants the
   app to find it quickly when someone walks up.
5. **iBeacon** (Apple's company ID 0x004C, type 0x02, length 0x15):
   UUID `8f3b2a10-c6e4-4d8f-a4e7-b3f1d5c2e214`, major **214**, minor **1**,
   measured power **−59 dBm** at 1 m. The UUID identifies the organization or
   app; major 214 is probably the room (it matches the room tag's URL) and
   minor 1 the door.
6. **Eddystone-URL** (Google's 0xFEAA, frame type 0x10): TX power −20 dBm at
   0 m, scheme 0x03 = `https://`, then `example`, then 0x01 = `.org/`, then
   `rm214`: **https://example.org/rm214**.
7. The band ("BenchFit 7A2C", appearance 0x00C1 = **Watch: Sports Watch**)
   and the lock ("BenchLock Front", in its scan response). The suffix 7A2C
   is the end of the band's address, a common habit.
8. 0xFFFF is reserved by the Bluetooth SIG "for use in internal and
   interoperability tests". A product is supposed to use its maker's
   assigned company ID. Seeing 0xFFFF in the wild usually means a
   prototype, a hobby project, or a company that skipped registering.
9. `6e400001-b5a3-f393-e0a9-e50e24dc0b1c` is the **Nordic UART Service**, a
   generic "serial port over BLE" from Nordic's SDK. The app probably sends
   the lock commands as raw bytes over it, a custom protocol to reverse next
   (with a connection capture or the app itself).
10. Only the **SCAN_RSP** packets, and only after the phone sends a
    SCAN_REQ to the lock (active scanning). The response comes about 150 µs
    later on the same channel.
11. Manufacturer data `01 54 10 4b 3f` (and so on): version 1, **steps** as a
    16-bit little-endian count (0x1054 = 4180, rising about 1.7 per
    second), **heart rate** in bpm (0x4B = 75, rising to about 83), and
    **battery** 63 %. Anyone within range can read the wearer's live step
    count and heart rate, with no pairing.
12. The fourth byte after the company ID is the **lock state**: 1 = locked,
    0 = unlocked. It changes to unlocked between 39.8 s and 41.3 s (relative
    time) and back to locked between 49.6 s and 52.4 s. Anyone who can hear
    the lock's scan responses can learn when the door is open. They need
    their own SCAN_REQ (any scanner can send one), or just to listen while
    the owner's phone does. BLE range is typically tens of meters, more
    with a good antenna.
13. From `ble_adv.py --rssi`: the door beacon starts strong (−45 dBm) and
    fades; the room tag peaks around 25 s (passed halfway); the lock climbs
    from −90 to −44 dBm. So the walk started at the door, passed the room
    tag, and ended at the lock. The band stays around −41 dBm because it's
    on the walker's wrist and moves with the sniffer.
14. Three clues link them: the manufacturer data is identical
    (`ffff 4253 01 07 e3a95c1d`, including a 4-byte token that never
    changes); each address stops just as the next starts; and the signal
    strength carries on smoothly across each change (the `--rssi` table).
    Address rotation only helps if *everything* identifying rotates with it:
    the payload should change (or drop the token) whenever the address does.
    This is a well-known real-world problem; see the research on BLE
    tracking via static payloads (for example, Becker et al., "Tracking
    Anonymized Bluetooth Devices", PETS 2019).

## Teaching notes

- The ordering in the questions mirrors real BLE recon: inventory (who's
  here), contents (what they say), then behavior over time (what leaks).
- Questions 11 and 12 are the "why this matters" moments. Ask what a
  better design would send: nothing sensitive in advertising at all, and
  the real data only over an encrypted, paired connection.
- Pairs well with power-side-channel (another BenchLock) for a lock-themed
  session: one attack on the hardware, one on the radio.
- Students without Wireshark can do everything with `ble_adv.py`; the
  decoding is by hand either way.

## What was tested

| Check | Result |
| --- | --- |
| `make_capture.py` regenerates the file byte-for-byte (fixed seed) | Same SHA-256 |
| tshark 4.x dissects every packet as LE LL, no CRC errors or malformed packets | 753 packets; only "Undecoded" notes (manufacturer and service data, as intended) |
| The README's display filters and field names | Checked with tshark |
| `ble_adv.py` (list, `--summary`, `--addr`, `--ad`, `--rssi`) and `decode_adv.py` | Work; output matches the answers above |
| Wireshark GUI steps (columns, Capture File Properties) | Not run |
| Windows, macOS | Not run; the Python scripts have no OS-specific code |
