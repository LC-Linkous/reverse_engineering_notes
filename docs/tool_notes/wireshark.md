# Wireshark

Captures network traffic and opens saved captures, decoding hundreds of
protocols layer by layer. `tshark` is its command-line version.

| | |
| --- | --- |
| **Category** | [Network Analysis Tools](../../README.md#network-analysis-tools) |
| **Cost** | Free, open source |
| **Platforms** | Windows, macOS, Linux |
| **Official docs** | [User's Guide](https://www.wireshark.org/docs/wsug_html/), [display filter reference](https://www.wireshark.org/docs/dfref/) |

## Install

See [LAB_SETUP.md](../LAB_SETUP.md#wireshark). Opening a saved file needs no
special permissions; only live capture does.

## First commands

In the GUI: **File → Open** a capture, type a display filter in the bar
above the packet list, and press Enter. Right-click any packet →
**Follow → TCP Stream** to see a whole conversation.

Display filters worth knowing:

```
ip.addr == 192.168.50.10        traffic to or from one host
tcp.port == 50555               one TCP port, either direction
tcp.stream eq 0                 the first TCP conversation
frame contains "password"       any packet containing that text
dns || dhcp                     two protocols at once
```

The same work from the command line:

```
capinfos capture.pcap                          # file summary: packets, times, format
tshark -r capture.pcap                         # one line per packet
tshark -r capture.pcap -Y "tcp.port == 50555"  # with a display filter
tshark -r capture.pcap -q -z conv,tcp          # TCP conversations
tshark -r capture.pcap -q -z io,phs            # protocol hierarchy
editcap -F pcap in.pcapng out.pcap             # convert pcapng to the older pcap format
```

**Statistics → Conversations**, **Statistics → Protocol Hierarchy**, and
**Analyze → Expert Information** are the fastest way to see what's in an
unfamiliar capture.

## Common problems

| Symptom | Fix |
| --- | --- |
| No interfaces to capture on | Windows: install Npcap (offered by the installer). Linux: allow non-root capture when installing, or add yourself to the `wireshark` group |
| A Lua dissector doesn't load | Wireshark skips Lua plugins when run as root; run it as your normal user |
| Another tool won't read a `.pcapng` | Convert it: `editcap -F pcap in.pcapng out.pcap` (pcapng-only metadata is lost) |
| Times look wrong | **View → Time Display Format** (seconds since start, since previous packet, or wall clock) |
| A protocol on an unusual port shows as plain TCP or UDP | Right-click → **Decode As…** and pick the protocol |

## Used in

- [unknown-protocol-pcap](../../src/unknown-protocol-pcap/)
- [pcapng-anatomy](../../src/pcapng-anatomy/)
- [examplecam-network-triage](../../src/examplecam-network-triage/)
- [ble-advertising-pcap](../../src/ble-advertising-pcap/)
- [usb-hid-capture](../../src/usb-hid-capture/)
