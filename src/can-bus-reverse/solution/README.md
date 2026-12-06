# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| `benchbus.dbc` | Every signal, as a DBC file (works with cantools and SavvyCAN) |
| `make_log.py` | Generates `../drive.log` |

## The bus

| ID | Rate | Bytes | Meaning |
| --- | --- | --- | --- |
| `0C9` | 50 Hz | 0–1 | Engine RPM, big-endian, 0.25 rpm/bit |
| | | 2 | Throttle, % |
| | | 6 | Rolling counter, 0–15 |
| | | 7 | Checksum: (sum of bytes 0–6 + 0xC9) mod 256 |
| `1A0` | 50 Hz | 0–1 | Vehicle speed, big-endian, 0.01 km/h/bit |
| | | 2 | Gear: 0 = P, 1 = R, 2 = N, 3 = D |
| | | 3 | Brake pedal (bit 0) |
| `2F1` | 10 Hz | 0 | Bit 0 = left signal, bit 1 = right, bit 2 = hazard (requested) |
| | | 1 | Headlights: 0 off, 1 low, 2 high |
| `3B4` | 5 Hz | 0 | Doors open: bit 0 driver, bit 1 passenger, bits 2–3 rear |
| | | 1 | Lock state: `00` unlocked, `0F` locked |
| `3E9` | event | 0 | Lock command: 1 = lock, 2 = unlock |
| | | 1 | Source: 1 = key fob, 2 = interior button |
| `4F0` | 1 Hz | 0–3 | Odometer, little-endian, 0.1 km/bit |
| | | 4 | Fuel, % |
| `5A0` | 2 Hz | 0, 1 | Cabin and outside temperature, °C + 40 |
| `100`, `260` | 20, 10 Hz | all | Never change: distractors |
| `6F1` | 1 Hz | 0 | Heartbeat counter |
| `7DF` / `7E8` | 1 Hz | | OBD-II request (mode 01, PID 0C) and reply |

## Answers

1. `100` and `260` never change. `0C9` and `1A0` are 50 Hz, `100` 20 Hz,
   `2F1` and `260` 10 Hz, `3B4` 5 Hz, `5A0` 2 Hz, `4F0`, `6F1`, `7DF`, and
   `7E8` 1 Hz. `3E9` appears six times: three frames at 4.0 s and three at 52.0 s.
2. `7DF` is the OBD-II broadcast request: `02 01 0C` = two bytes follow,
   mode 01 (current data), PID 0C (engine RPM). `7E8` is the engine's reply:
   `04 41 0C A B`. At 24.25 s, `A B` = `2A 95`: (256 × 42 + 149) / 4 = 2725 rpm.
3. `3B4` byte 0: bit 0 (`01`) is set 1.0–3.2 s, the driver's door; bit 1
   (`02`) 53.0–55.0 s, the passenger's.
4. `3B4` byte 1 is the **state**: `0F` (locked) from 4.0 s, `00` (unlocked)
   from 52.0 s, repeated five times a second. `3E9` is the **command**: sent
   three times per press, `01 02` at 4.0 s (lock, interior button) and
   `02 01` at 52.0 s (unlock, key fob). That matches the notes.
5. `2F1` byte 0: bit 0 (`01`) from 25.0 to 31.0 s is the left signal; bit 2
   (`04`) from 44.0 to 48.0 s is the hazards. A steady bit means it's the
   *request* (the stalk or switch position); the module that drives the lamps
   does the blinking. Byte 1 (`01` from 6.5 s) is the headlights.
6. `1A0` byte 2 is the gear (`00` P, `03` D, D from 10 to 50 s); byte 3 bit
   0 is the brake (8.5–12, 35–42.5, and 49–50.5 s).
7. `1A0` bytes 0–1, big-endian, × 0.01: about `13 F5` = 5109 → 51.09 km/h
   while cruising.
8. `0C9` bytes 0–1, big-endian. At 25.0 s, `2A 89` = 10889; OBD-II says
   about 2725 rpm; 2725 / 10889 ≈ 0.25. So RPM = raw × 0.25. Idle is about 780 rpm.
9. Byte 6 counts 0–15 and wraps. Byte 7 = (bytes 0–6 summed + 0xC9) mod 256:
   the low byte of the message's own ID is added in. A counter lets a receiver
   notice lost, repeated, or stuck messages; the checksum catches corruption
   and messages that come from the wrong ID or software. Neither is security:
   anyone who knows the formula can compute them. Injected frames would need to
   get both right to be accepted, and here they're easy to work out.
10. `4F0` bytes 0–3, little-endian, × 0.1 km: 18342.6 km at the start and
    18342.9 km at the end, so about 0.3 km. Byte 4 is fuel, 63%. `5A0`: byte 0
    is the cabin (`3B`–`3E` → 19–22 °C) and byte 1 the outside (`24` = 36 →
    −4 °C), both with an offset of 40.
11. Any device on the bus could send `3E9 02 01 00 00` and the body module
    would unlock the doors: CAN frames carry no sender identity and no
    authentication, so the receiver can't tell a real key fob from an attacker
    with a $20 adapter. Protections: a gateway between the OBD-II port and the
    body bus that blocks or filters messages; physical security of the bus
    wiring; and, in newer designs, authenticated messages (AUTOSAR SecOC adds a
    cryptographic MAC and a freshness counter, so a forged or replayed frame is
    rejected).

## Rebuilding

```
python make_log.py
```

The drive is described in `state()`: change the event times there (and in
`drive_notes.txt`) for a variant. The signal layout is in the frame builders
and `benchbus.dbc`; keep them in step.

## What was tested

`drive.log` was decoded with cantools 45 and `benchbus.dbc` at the times
above, all 3,000 engine checksums were verified, every `can_log.py` command
was run, and `tshark` opened the log as CAN frames. The `vcan` replay and
SavvyCAN weren't run here.
