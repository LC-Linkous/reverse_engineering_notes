# Solution and Instructor Notes

Spoilers for [the exercise](../README.md).

| File | Purpose |
| --- | --- |
| [`SPEC.md`](SPEC.md) | The frame format, message types, what happens in the session, and answers to the README questions |
| `protocol.py` | The protocol: frame builder, payload builders, stream parser |
| `decode.py` | Reference decoder: reassembles each direction and splits frames on the length field |
| `benchlink.lua` | Wireshark dissector for the protocol |
| `make_capture.py` | Generates `capture.pcap` |

## Running the reference decoder

```
python decode.py                 # decodes ../capture.pcap
python decode.py variant.pcap
```

## Loading the dissector

```
wireshark -X lua_script:benchlink.lua ../capture.pcap
tshark -X lua_script:benchlink.lua -r ../capture.pcap -Y benchlink
```

To load it every time, copy it into Wireshark's personal Lua plugins folder
(Help → About Wireshark → Folders). Wireshark doesn't run Lua scripts when
it's started as root, so on Linux run it as your normal user.

Useful display filters once it's loaded: `benchlink.type == 0x10` (readings),
`benchlink.checksum_ok == 0`, `benchlink.temp_raw < 0`.

## Making a new capture for an assignment

```
python make_capture.py --seed 7 --device LAB-B2 --rounds 12 -o variant.pcap
```

The seed changes the values, timing, ports, and session id. The format and the
three things to find (the negative temperature, the rejected and resent frame,
and the segment with two readings) are always there, so `SPEC.md` still
applies. Giving each student or group a different seed means they can't share
values, only methods.

## What was tested

| Check | Result |
| --- | --- |
| `make_capture.py` regenerates `../capture.pcap` (fixed default seed) | Same bytes each run |
| `decode.py` parses the capture and prints all frames | Works; finds the negative temperature, the rejected/resent frame, and the two-reading segment |
| `benchlink.lua` dissector in tshark (run as a non-root user) | Loads; the `benchlink.*` fields and the display filters work |
| Wireshark GUI steps | Not run |
| Windows, macOS | Not run; the Python scripts have no OS-specific code |
