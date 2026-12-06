# Reverse an Unknown Protocol from a Capture

A bench sensor talks to a data collector over TCP using a protocol nobody
documented. You have one packet capture of a full session. Work out the
message format from the bytes alone, then write a decoder for it.

| | |
| --- | --- |
| **Topic** | Network Analysis → Protocol Analysis ([README](../../README.md#network-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [Wireshark](https://www.wireshark.org/), Python 3, `scapy` |
| **Time** | 1–2 hours |

> **Scope.** The protocol and the capture are made up for this exercise. The
> same method applies to traffic from devices you own; capturing other
> people's traffic needs their permission.

> **Spoilers.** [`solution/`](solution/) has the full format, a reference
> decoder, and a Wireshark dissector. Leave it closed until you've tried.

## What you will learn

- How to reverse a binary protocol by comparing many messages
- Field-finding habits: constant bytes, counters, length fields, checksums
- Why TCP is a byte stream, not a message stream, and what that means for a decoder
- How to turn your findings into a decoder that runs on other captures

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Wireshark | 3.6 or newer (written against 4.2) | [wireshark.org/download](https://www.wireshark.org/download.html) |
| Python | 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| `scapy` | 2.5 or newer | Installed in step 2 from `requirements.txt` |

You only open a saved file here, so Wireshark doesn't need capture
permissions; the defaults from its installer are fine.

### Before you start

- It helps to know what hexadecimal is and that a byte is two hex digits.
  Everything else is worked out in the exercise.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/unknown-protocol-pcap
```

### 2. Install the Python dependency

```
pip install -r requirements.txt
```

Check it worked:

```
python explore_capture.py
```

You should see a list of packets, each with a hex dump. The first is packet
`#4`, a 20-byte message from client to server.

### 3. Open the capture in Wireshark

Open `capture.pcap` (**File → Open**). Wireshark doesn't know this protocol,
so each data packet shows up as plain TCP with a payload. To see one
direction's bytes together: right-click a packet → **Follow → TCP Stream**,
set **Show data as** to **Hex Dump**, and pick one direction at a time from
the drop-down at the bottom.

### 4. Compare messages

Work through the questions in [What to look for](#what-to-look-for), using
Wireshark and the starter script side by side:

```
python explore_capture.py                    # every data segment, in order
python explore_capture.py --stream client    # one direction as a single byte stream
python explore_capture.py --stream server
```

Writing your notes as a field table (offset, size, meaning) as you go makes
the next step easier.

### 5. Write the decoder

Open `explore_capture.py` and fill in `decode_segment()` at the bottom. It
gets each segment's bytes and returns a string to print under the hex dump.
Add one field at a time and re-run the script to check yourself.

### 6. Check your answers

When you're done, or stuck, compare with [`solution/SPEC.md`](solution/SPEC.md),
and run the reference decoder:

```
python solution/decode.py
```

## What to look for

Work through these in order. Each answer makes the next one easier.

1. **Who's who.** Which side opens the connection? Which port is the
   protocol using?
2. **Constants.** What do the first bytes of every message have in common?
3. **Message types.** One byte early in each message takes only a handful of
   values. List them and guess what each kind of message does.
4. **Counters.** Find a 2-byte field that goes up by one each time a side
   sends. Does each side keep its own count?
5. **Length.** Compare messages of different sizes. Which field tells a
   decoder how many bytes follow?
6. **The first message.** Decode it completely. It contains a name and two
   small numbers.
7. **Readings.** Most of the device's messages carry the same 7-byte payload. Work out its
   four fields and their units. Two sensors are reporting; one of them is in
   a freezer.
8. **The last byte.** Every message ends with one byte that looks random.
   Find the message the collector rejected and the copy that was sent again
   right after it. What differs between them, and what does that tell you
   about the last byte? Then work out how it's calculated.
9. **The odd packet.** One TCP segment is twice the usual size. What's in it,
   and what does your decoder have to do to handle it?

<details>
<summary>Hints</summary>

- 2: Look at the ASCII column.
- 5: The field counts the payload only, not the header or the last byte.
- 7: Try reading the second and third bytes as one signed 16-bit number, then divide by 100.
- 8: Compare the bad copy and the good copy byte by byte. Only one byte differs. Try adding up the other bytes.
- 9: Don't decode segment by segment. Join each direction into one stream
  (`--stream`) and use the length field to find where each message ends.

</details>

**Stretch goals**

- Run your decoder on a capture made with a different seed
  (`python solution/make_capture.py --seed 7 -o variant.pcap`) without
  peeking at the solution code.
- Write a Wireshark Lua dissector so the protocol decodes inside Wireshark.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| `ModuleNotFoundError: No module named 'scapy'` | Run `pip install -r requirements.txt` |
| Your decoder loses track partway through | You're decoding per segment; reassemble the stream first (question 9) |
| Temperatures come out near 65,000 | That field is signed; read it as a signed 16-bit value |

## Files

| File | Purpose |
| --- | --- |
| `capture.pcap` | The session to analyze |
| `explore_capture.py` | Starter script: hex view of every payload, with a decoder stub to fill in |
| `requirements.txt` | Python dependency (`scapy`) |
| `solution/` | Spoilers: format spec, reference decoder, Wireshark dissector, capture generator |
