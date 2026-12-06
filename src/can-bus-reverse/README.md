# CAN Bus Reverse

A logger on a (made-up) car's OBD-II port recorded a minute of its CAN bus
while the driver did a short loop of a parking lot. You have the log and the
driver's rough notes, and nothing else: no list of message IDs and no
signal definitions. Match what the driver did to what changed on the bus,
work out each signal's position and scaling, and decide what that means for
the car's security.

| | |
| --- | --- |
| **Topic** | Hardware Analysis → Signal Analysis / Automotive ([README](../../README.md#signal-analysis)) |
| **Gear** | None; the log is included |
| **Software** | Python 3 (`can_log.py` included), and optionally Wireshark, SavvyCAN, or can-utils |
| **Time** | 1½–2 hours |

> **Scope.** The car and its messages are made up. On a real vehicle, only
> log the bus of a car you own, read-only, and never send messages while it's
> moving: CAN has no authentication, and a bad message can affect brakes or
> steering.

> **Spoilers.** [`solution/`](solution/) has the answers, a DBC file
> describing every signal, and the script that makes the log. Leave it
> closed until you've tried.

## What you will learn

- What a CAN log looks like: timestamps, 11-bit IDs, up to 8 data bytes
- How to reverse a bus by correlating changes with known events
- How to find a signal's bytes, byte order, and scaling, and how to check
  your scaling against a standard (OBD-II)
- What rolling counters and checksums are for, and how to work one out
- Why an unauthenticated lock command on a shared bus is a security problem

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/); `can_log.py` needs nothing else, and `plot` needs `pip install -r requirements.txt` (matplotlib) |
| Wireshark (optional) | 3.6 or newer | Opens candump logs directly: **File → Open** `drive.log` |
| SavvyCAN (optional) | Any | A CAN reverse-engineering GUI for Windows, macOS, and Linux: [savvycan.com](https://www.savvycan.com/) |
| can-utils (optional, Linux) | Any | `sudo apt install can-utils`, for replaying the log (step 4) |

### Before you start

- Know hexadecimal and bytes. The [unknown-protocol-pcap](../unknown-protocol-pcap/)
  demo practices the same "compare many messages" method on a network protocol.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/can-bus-reverse
```

Open `drive_notes.txt` and keep it in view.

### 2. Survey the bus

```
python can_log.py summary
```

You should see 12 IDs, from `0C9` to `7E8`, with their rates and a short
description of each byte. Questions 1–2 go with this step.

### 3. Match the events

For each thing in the driver's notes, find what changed around that time:

```
python can_log.py changes 3B4                  # only frames where an ID's data changed
python can_log.py compare 2F1 20-24 26-30      # which bytes differ between two windows
python can_log.py show 0C9 --from 5 --to 9 --every 10
python can_log.py plot 1A0 0:2                 # bytes 0-1 as one number, over time (writes plot.png)
```

Questions 3–10 go with this step.

### 4. Optional: watch it live (Linux)

Replay the log onto a virtual CAN interface and watch it with `cansniffer`,
which highlights bytes as they change:

```
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0
canplayer -I drive.log vcan0=can0 &
cansniffer -c vcan0
```

In SavvyCAN, **File → Load Log File** and choose the candump format; its
**Frame Info** and graphing windows do the same job as `can_log.py`.

### 5. Think about the security

Question 11.

## What to look for

**The survey (step 2)**

1. Which IDs never change? Which are sent many times a second, and which only
   rarely? One ID appears only six times: when?
2. Two IDs use the standard OBD-II diagnostic addresses. Which, and what's
   being asked and answered? Use the standard formula for PID `0C` to turn one
   reply into an engine speed.

**The events (step 3)**

3. Which ID and bits show the doors? Which bit is the driver's door, and
   which the passenger's?
4. Two different IDs change around the times the car was locked and
   unlocked. Which one reports the lock *state*, and which one is the lock
   *command*? What does the command say about how each was done?
5. Which ID and bits are the turn signal and the hazard lights? The bit stays
   set the whole time the signal is on, instead of blinking. What does that
   suggest the message carries?
6. Which ID carries the gear and the brake pedal? What are the values for
   Park and Drive?
7. Which bytes are vehicle speed, in what byte order? Find a scale that gives
   about 50 km/h while cruising.
8. Which bytes are engine RPM? Work out the scale by comparing them with the
   OBD-II replies at the same moments.
9. The engine message's last two bytes: one counts, and one looks random.
   What's the counter's range? Work out how the last byte is computed. Why
   would a car put a counter and a checksum in a message?
10. Two slow IDs are the odometer and temperatures. What byte order and
    scale make sense for each? How far did the car go, and what's the outside
    temperature?

**The point**

11. Anything plugged into this bus can send any ID. What would happen if a
    device sent ID `3E9` with the "unlock" value? What protects a car against
    that, and what would a designer add?

<details>
<summary>Hints</summary>

- 1: `const` means the byte never changes; an ID where every byte is `const` carries nothing you can use.
- 2: OBD-II requests go to `7DF`, and the engine answers on `7E8`. A reply to
  mode 01 starts with `41` and the PID; RPM = (256 × A + B) / 4.
- 3: `changes 3B4` shows the times; compare with the notes.
- 4: A command is sent once per press (a few times, to be safe); a state is
  repeated all the time.
- 7: Try bytes 0–1 big-endian with a scale of 0.01.
- 8: If RPM = raw × scale, then scale = RPM / raw.
- 9: Add up bytes 0–6. Compare with byte 7. What's left over is the same
  every time; where else does that number appear?
- 10: The odometer value changes in its *first* byte, so it's little-endian.
  Temperatures are often stored with an offset of 40.

</details>

**Stretch goals**

- Write a DBC file for the signals you found, and decode the log with it:
  `pip install cantools`, then `python -m cantools decode your.dbc < drive.log`.
  SavvyCAN can load the same DBC.
- Plot RPM and speed together. What's the ratio between them while cruising,
  and what does that tell you about the gear?

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `plot` fails | `pip install -r requirements.txt` (matplotlib) |
| Wireshark shows CAN frames but no signals | Expected: it decodes the frame, not this car's made-up signals |
| `ip link add ... type vcan` fails | The `vcan` kernel module isn't available (common in containers and WSL); use `can_log.py` |
| Times don't match the notes exactly | They're the driver's estimates; look for the nearest change |

## Files

| File | Purpose |
| --- | --- |
| `drive.log` | The CAN log, in `candump -l` format |
| `drive_notes.txt` | The driver's notes, with rough times |
| `can_log.py` | Summary, show, changes, compare, and plot for a candump log |
| `requirements.txt` | Optional: matplotlib for `plot` |
| `solution/` | Spoilers: answers, `benchbus.dbc`, and the log generator |
