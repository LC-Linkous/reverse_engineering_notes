# ExampleCam Network Triage

The technician from [pcapng-anatomy](../pcapng-anatomy/) went back to bench 3,
mirrored every port on the bench switch to their laptop, and rebooted the
(made-up) ExampleCam200 camera. The capture covers about 95 seconds.
Most of it is the camera doing camera things. Some of it isn't. Work through
it with Wireshark's standard triage tools, the way you would with an
unfamiliar capture, and write up what happened.

| | |
| --- | --- |
| **Topic** | Network Analysis → Protocol Analysis / Network Forensics ([README](../../README.md#protocol-analysis)) |
| **Gear** | None; the capture is included |
| **Software** | [Wireshark](https://www.wireshark.org/) |
| **Time** | 1½–2 hours |

> **Scope.** The camera, the people, and every address, password, and key
> here are made up. The script downloaded in the capture is a harmless
> stand-in that only writes a marker file and sends a heartbeat. The
> techniques (reading what devices send in the clear, finding a backdoor
> in use) are the real lesson; use them on networks you own or are asked to
> look at.

> **Spoilers.** [`solution/`](solution/) has the answers, a timeline, and
> the script that builds the capture. Leave it closed until you've tried.

## What you will learn

- A triage routine for an unknown capture: Capture File Properties, Protocol
  Hierarchy, Endpoints, Conversations, then individual streams
- How to identify devices from DHCP, MAC address manufacturers, and announcements
- What a device leaks over plain-text protocols (HTTP, MQTT, RTSP), and
  what HTTPS still shows without keys
- How to read a protocol on a port Wireshark doesn't recognize (**Decode As**)
- How to recover files from a capture (**Export Objects**)
- How to spot a periodic "heartbeat" connection, and how to turn findings into a timeline

## What you need

### Hardware

- Any computer (Windows, macOS, or Linux). Nothing to plug in.

### Software

| What | Version | Get it |
| --- | --- | --- |
| Wireshark | 3.6 or newer (written against 4.2) | [wireshark.org/download](https://www.wireshark.org/download.html); see [LAB_SETUP](../../docs/LAB_SETUP.md#wireshark) |

### Before you start

- [firmware-carving](../firmware-carving/) and [pcapng-anatomy](../pcapng-anatomy/)
  set up this story, and several answers here connect to them, but neither is
  required.
- The [Wireshark tool note](../../docs/tool_notes/wireshark.md) has the
  display filters you'll want.

## Steps

### 1. Get the files

Clone the repository, or use **Code → Download ZIP** on GitHub and unzip it.
Then open a terminal in this folder:

```
git clone https://github.com/LC-Linkous/reverse_engineering_notes.git
cd reverse_engineering_notes/src/examplecam-network-triage
```

### 2. Get the overview

Open `bench3-mirror.pcapng` in Wireshark. Before reading packets:

1. **Statistics → Capture File Properties**: how long, how many packets, any comments.
2. **Statistics → Protocol Hierarchy**: which protocols are in the file.
3. **View → Name Resolution → Resolve Physical Addresses** (on by default),
   then **Statistics → Endpoints**, **Ethernet** tab: which devices are on
   the wire, by manufacturer.
4. **Statistics → Conversations**, **TCP** and **UDP** tabs: who talks to
   whom, on which ports, for how long.

Questions 1–3 go with this step.

### 3. Follow the camera's boot

Use display filters to look at one protocol at a time: `dhcp`, `dns`,
`tls`, `ssdp`, `mqtt`. Expand the packet details to read the fields.
Questions 4–7 go with this step.

### 4. Follow the technician

Filter on `http` and `rtsp`. Use **File → Export Objects → HTTP** to see the
files that crossed the network. Questions 8–10 go with this step.

### 5. Find the incident

1. In **Conversations → TCP**, find the conversations that aren't on a
   port Wireshark decoded.
2. Right-click a packet from the one on port **2323** → **Decode As…**, and
   set that port to **TELNET**.
3. Right-click it again → **Follow → TCP Stream**.
4. For the traffic that follows, try **Statistics → I/O Graphs** with a
   display filter for its port.

Questions 11–14 go with this step.

## What to look for

**The overview (step 2)**

1. Which protocols are in the capture? Which are encrypted and which aren't?
2. How many devices are on the bench network? Using the manufacturer names
   in Endpoints, and the IP addresses each one uses, what is each device?
   Which one don't you have an explanation for yet?
3. Which conversations leave the local network (192.168.50.0/24)? Do you
   recognize all of the outside addresses?

**The camera's boot (step 3)**

4. What does the camera say about itself in its DHCP request? What settings
   does the network give it?
5. Which servers does the camera look up, and connect to? You can't decrypt
   its HTTPS (there are no keys in this file). What can you still tell about it?
6. What does the camera announce with SSDP, and to whom?
7. The camera talks to an MQTT broker in plain text. What does it log in
   with, which topics does it use, and what's in its telemetry? The broker
   sends it a command; what is it? Anyone on the path can read this; what
   else could they do?

**The technician (step 4)**

8. How does the technician log in to the web interface, and what can anyone
   on the network see? What does Export Objects recover? Look at the snapshot.
9. How does the video player authenticate to the RTSP stream? Decode it.
   Where is the actual video, and how long did they watch?
10. How many times does the admin password cross the network in a form
    anyone can read, and in which protocols?

**The incident (step 5)**

11. What's on port 2323? Who connected, when, and did they need a password?
    What did they do?
12. What did the camera download, and from where? Export it: what does the
    script say it does?
13. What new traffic does the camera start sending after that? Describe the
    pattern: when, how often, what it sends. How would you spot this on a
    network with thousands of devices?
14. Put it together: write a timeline (times relative to the first packet),
    the chain of weaknesses that made it possible, and what you'd do next.

<details>
<summary>Hints</summary>

- 2: The Ethernet tab names manufacturers from the first three bytes of each MAC address.
- 4: Look at DHCP options 12 and 60.
- 5: The ClientHello isn't encrypted; look for the server name.
- 7: Expand the MQTT layer; `mqtt.msgtype == 3` shows only PUBLISH messages.
- 9: The `Authorization: Basic` value is Base64. Wireshark's RTP streams are
  under **Telephony → RTP → RTP Streams**.
- 11: The [firmware-carving](../firmware-carving/) image's startup script
  has the answer to "what's on 2323".
- 13: Try `tcp.port == 4444 && tcp.flags.syn == 1` and look at the times.

</details>

**Stretch goals**

- Write one display filter that shows only the incident's traffic.
- Make coloring rules (**View → Coloring Rules**) for ports 2323 and 4444, so
  they stand out the next time you open a capture from this bench.
- Do the whole triage from the command line with `tshark -z` (see the
  [Wireshark tool note](../../docs/tool_notes/wireshark.md)).

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| Port 2323 shows only as TCP with data | It's not a standard telnet port: use **Decode As** (step 5) |
| Endpoints shows raw MAC addresses | **View → Name Resolution → Resolve Physical Addresses** is off |
| MQTT shows as plain TCP | Wireshark older than 3.0, or MQTT turned off under **Analyze → Enabled Protocols** |
| Export Objects is empty | Choose **HTTP** in the Export Objects menu, not another protocol |

## Files

| File | Purpose |
| --- | --- |
| `bench3-mirror.pcapng` | The capture |
| `solution/` | Spoilers: answers, timeline, and the script that builds the capture |
